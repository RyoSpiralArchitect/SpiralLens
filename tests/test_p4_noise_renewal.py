"""Unregistered IDs only: pairing, chronology, integrity and reliability tests."""

from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_noise_renewal import acquire as acq, panel, reliability as audit  # noqa: E402


def forbid(*args, **kwargs):
    pytest.fail("measurement boundary crossed")


def test_no_endpoint_before_seal(monkeypatch):
    original = acq.parent._evaluation_rows
    seen = []

    def watch(c, d, *args):
        assert abs(d) < 37e-6
        seen.append(round(abs(d) * 1e6))
        return original(c, d, *args)

    monkeypatch.setattr(acq.parent, "_evaluation_rows", watch)
    monkeypatch.setattr(acq, "endpoint", forbid)
    monkeypatch.setattr(acq, "fresh_noises", forbid)
    acq.prefix(9)
    assert seen == [0, 3, 6, 9, 12, 18, 24, 36]


def test_inherited_history_and_five_independent_draws():
    p = acq.prefix(9)
    e = acq.endpoint(9)
    old = acq.parent.cohort_evaluation(9)["cells"]
    for item, cell in zip(p["history"], old[:8], strict=True):
        assert item["rows_sha256"] == panel.archive.digest(
            panel.archive.canonical(cell["rows"])
        )
    assert old[8]["rows"] == e["arms"]["shared"]["rows"]
    assert old[8]["offset"] == e["offset"]
    for i, (role, size) in enumerate(zip(acq.ROLES, (5, 5, 4, 25, 25), strict=True)):
        a = np.random.default_rng(
            np.random.SeedSequence([20261226, 9, 3, 0, i])
        ).normal(size=(size, 128, 3))
        assert acq.RAW.k.HASH(a) == e["arms"]["fresh"]["noise"][role]
        assert p["noise"][role] != e["arms"]["fresh"]["noise"][role]
    panel.validate_endpoint(p, e)


def test_ineligible_stays_out_and_tamper_fails():
    p = acq.prefix(5)
    e = acq.endpoint(5)
    history = deepcopy(p["history"])
    for h in history:
        h["states"]["plus"]["single"] = acq.reader.ONE
    history[1]["states"]["plus"]["single"] = acq.reader.TWO
    m = acq.membership(history, "plus")
    assert m["history"] == "split" and m["first_split"] == 3
    history[1]["states"]["plus"]["single"] = acq.reader.EXTERNAL_VETO
    assert acq.membership(history, "plus")["history"] == "incomplete"
    p["groups"]["plus"]["group"] = "unavailable"
    with pytest.raises(ValueError, match="grouping"):
        panel.validate_prefix(5, p)
    e["arms"]["fresh"]["noise"]["off"] = p["noise"]["off"]
    with pytest.raises(ValueError, match="reused"):
        panel.validate_endpoint(p, e)
    e["offset"] = [-x for x in e["offset"]]
    with pytest.raises(ValueError, match="displacement"):
        panel.validate_endpoint(p, e)


@pytest.mark.parametrize("k,n", [(0, 546), (546, 546), (1, 1100), (70, 200)])
def test_exact_limits(k, n):
    tail = 0.05 / 12
    low, high = audit.bounds(k, n, tail)
    if k:
        assert binom.sf(k - 1, n, low) == pytest.approx(tail)
    else:
        assert low == 0
    if k < n:
        assert binom.cdf(k, n, high) == pytest.approx(tail)
    else:
        assert high == 1


def test_rare_event_and_empty_limits():
    assert not audit.check(0, 545, upper=True)["passed"]
    assert audit.check(0, 546, upper=True)["passed"]
    assert audit.check(0, 0, upper=True)["passed"] is None
    for k, n in ((True, 2), (3, 2), (-1, 5), (0, -1)):
        with pytest.raises(ValueError):
            audit.bounds(k, n, 0.05)


def test_contrast():
    r = ("retained", "one", "one")
    a = ("failed", "split", "split")
    b = ("failed", "one", "split")

    def classify(rows, incomplete=False):
        return audit.contrast(rows, incomplete_history=incomplete)

    rows = [r] * 200 + [a] * 50 + [b] * 150
    result = classify(rows)
    assert result["status"] == "persists"
    assert result["shared_by_fresh"]["failed"]["one"]["split"] == 150
    assert result["fresh_minus_shared"] == 0.75
    assert classify(rows[1:])["status"] == "unevaluable"
    assert classify(rows, True)["status"] == "unevaluable"
    for extra in (("retained", "one", "unknown"), ("unavailable", "split", "one")):
        assert classify(rows + [extra])["status"] == "unevaluable"
    assert classify([r] * 200 + [b] * 200)["status"] == "shared_not_reproduced"
    assert (
        classify([r] * 200 + [("failed", "split", "one")] * 200)["status"]
        == "renewal_not_supported"
    )


def test_live_screen_cost_and_missingness():
    good = dict(
        group="retained",
        live="retained",
        single="one",
        forward=True,
        reverse=True,
        pair_unknown=False,
        interval_failure=False,
    )

    def audit_with(*extra, base=good):
        return audit.envelope([base] * 1000 + list(extra), incomplete_history=False)

    assert audit_with()["live_status"] == "met"
    for override in (
        dict(group="unavailable"),
        dict(single="unknown"),
        dict(pair_unknown=True, forward=False),
        dict(live="unavailable"),
    ):
        assert audit_with({**good, **override})["live_status"] == "unevaluable"
    assert (
        audit_with(base={**good, "interval_failure": True})["live_status"] == "not_met"
    )
    assert audit_with(base={**good, "reverse": False})["live_status"] == "not_met"
    assert audit_with(base={**good, "live": "failed"})["live_status"] == "unevaluable"
    lost = {**good, "single": "split", "live": "failed", "interval_failure": True}
    struck = audit_with(*[lost] * 100)
    assert struck["prior_status"] == "not_met" and struck["live_status"] == "met"
    assert struck["two_outside"] == dict(forward=100, reverse=100)
    kept = audit_with(*[{**lost, "live": "retained"}] * 100)
    assert kept["live_checks"]["kept"]["events"] == 1100
    assert kept["live_status"] == "not_met"


def test_seal_replay_and_retally(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (5, 6))
    p, e = tmp_path / "pilot", tmp_path / "eval"
    seal = panel.seal_pilots(p)
    with pytest.raises(FileExistsError):
        panel.seal_pilots(p)
    with monkeypatch.context() as stop:
        stop.setattr(acq, "endpoint", forbid)
        with pytest.raises(ValueError, match="wrong seal"):
            panel.evaluate(p, "x", e)
        stop.setattr(panel, "inputs", lambda: {})
        with pytest.raises(ValueError, match="live input"):
            panel.evaluate(p, seal, e)
    assert not e.exists()
    digest = panel.evaluate(p, seal, e)
    assert panel.seal_pilots(p, workers=2, verify=True) == seal
    assert panel.evaluate(p, seal, e, workers=2, verify=True) == digest
    monkeypatch.setattr(acq, "prefix", forbid)
    monkeypatch.setattr(acq, "endpoint", forbid)
    assert panel.retally(p, seal, e, digest)["primary"] == "unevaluable"
    with pytest.raises(ValueError, match="manifest"):
        panel.retally(p, seal, e, "x")
    (e / "summary.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="manifest"):
        panel.retally(p, seal, e, digest)
