"""Development IDs only. Never open a registered target here."""

from copy import deepcopy
import gzip
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_blank_factorial import acquire as a, analysis, links, panel, policy as pol  # noqa: E402


def forbid(*args, **kwargs):
    pytest.fail("measurement boundary crossed")


def test_only_blanks_before_seal(monkeypatch):
    seen = []
    raw = a.source._evaluation_rows

    def watch(c, d, noise, geometry, on):
        seen.append((round(abs(d) * 1e6), tuple(on)))
        return raw(c, d, noise, geometry, on)

    monkeypatch.setattr(a.source, "_evaluation_rows", watch)
    monkeypatch.setattr(a.old, "endpoint", forbid)
    a.pilot(9)
    assert seen == [(r, a.old.FIXTURES) for r in a.old.RADII] + [(48, ("zero",))] * 4
    seen.clear()
    monkeypatch.setattr(a, "replacement", forbid)
    a.target(9)
    assert seen == [(48, a.TARGETS)]


@pytest.fixture(scope="module")
def dev():
    return a.pilot(76), a.target(76)


def test_parent_equivalence_and_streams(dev):
    p, e = dev
    prev = a.old.prefix(76)
    fresh = a.old.endpoint(76)["arms"]["fresh"]
    assert p["groups"] == prev["groups"]
    for h, cell in zip(p["history"], prev["history"], strict=True):
        assert h["rows_sha256"] == cell["rows_sha256"]
    final = p["history"][-1]["states"]["minus"]
    assert final["misses"] == {}
    assert final["exceptions"]["reverse-d160"]["separation_covered"] is False
    assert e["rows"] == [r for r in fresh["rows"] if r["fixture"] != "zero"]
    assert p["blanks"]["SS"]["rows"] == [
        a._compact(r) for r in fresh["rows"] if r["fixture"] == "zero"
    ]
    for i, (role, n) in enumerate(zip(a.ROLES, (5, 5, 4, 25, 25), strict=True)):
        for arm in pol.ARMS:
            shared = arm[0 if role == "on" else 1] == "S"
            noise = np.random.default_rng(
                np.random.SeedSequence([20261226, 76, 3 if shared else 4, 0, i])
            ).normal(size=(n, 128, 3))
            assert p["blanks"][arm]["noise"][role] == a.raw.k.HASH(noise)


def test_fail_on_mispairing(dev):
    pilot, endpoint = dev
    seen = set()
    links.validate_pilot(76, pilot, seen)
    links.validate_target(pilot, endpoint)
    with pytest.raises(ValueError, match="across IDs"):
        links.validate_pilot(76, pilot, seen)
    for keys, value in [
        (("blanks", "IS", "noise", "on"), pilot["noise"]["on"]),
        (("blanks", "II", "rows", 2, "on_hash"), "0" * 64),
        (("blanks", "SI", "rows", 1, "off_hash"), "1" * 64),
        (("blanks", "II", "decision", "choice"), "winner"),
        (("blanks", "SS", "rows", 1, "external_ok"), False),
        (("history", -1, "offset"), [0, 0]),
        (
            ("history", -1, "states", "minus", "exceptions", "reverse-d160", "lower"),
            0.0,
        ),
        (("groups", "plus", "history"), "extra"),
    ]:
        p = deepcopy(pilot)
        obj = p
        for k in keys[:-1]:
            obj = obj[k]
        obj[keys[-1]] = value
        with pytest.raises(ValueError):
            links.validate_pilot(76, p, set())
    for key, value in (
        ("external_seal", "changed"),
        ("cohort", 75),
        ("fixture", "zero"),
        ("on_hash", "0" * 64),
        ("separation_covered", False),
        ("bx", 9),
    ):
        e = deepcopy(endpoint)
        e["rows"][0][key] = value
        with pytest.raises(ValueError):
            links.validate_target(pilot, e)
    with pytest.raises(ValueError, match="duplicate"):
        analysis.summarize([dev, dev])


@pytest.mark.parametrize("states", list(product(pol.GROUPS, repeat=4)))
def test_controls_alone(states):
    prior = dict(zip(pol.SIDES, states[:2], strict=True))
    live = dict(zip(pol.SIDES, states[2:], strict=True))
    d = pol.decide(prior, live)
    both = [s for s in pol.SIDES if prior[s] == live[s] == "retained"]
    expect = (
        "unavailable"
        if "unavailable" in states
        else ("both" if len(both) == 2 else both[0] if both else "neither")
    )
    assert d["choice"] == expect
    assert [s for s in pol.SIDES if d["fixed"][s] == "retained"] == both


def test_no_extra_fields_or_outcome_ties():
    yes = dict.fromkeys(pol.SIDES, "retained")
    with pytest.raises(ValueError):
        pol.decide({**yes, "angle": 80}, yes)
    for unexpected in ("split", True, None):
        with pytest.raises(ValueError):
            pol.decide(yes, dict(yes, minus=unexpected))
    for name in ("both", "neither", "unavailable"):
        p = {"decision": {"SI": {"choice": name}}}
        assert analysis._selected(p, "SI", "unique") is None


@pytest.mark.parametrize(
    "added,removed", [(0, 0), (5, 0), (6, 0), (2, 7), (9, 2), (22, 4), (0, 12)]
)
def test_exact_paired_test(added, removed):
    d = added + removed
    table = pol.paired(
        [(False, True)] * added
        + [(True, False)] * removed
        + [(True, True)] * 2
        + [(False, False)] * (198 - d)
    )
    p = binomtest(added, d, alternative="greater").pvalue if d else 1.0
    assert table["difference"] == (added - removed) / 200
    out = pol.primary(table, incomplete=False)
    assert out["p"] == pytest.approx(p)
    assert (out["status"] == "increase_supported") == (p <= 0.025)
    assert pol.primary(table, incomplete=True)["status"] == "unevaluable"
    assert pol.primary({**table, "n": 199}, incomplete=False)["p"] is None
    assert pol.primary({**table, "unknown": 1}, incomplete=False)["p"] is None


def test_limits_and_unknowns():
    assert pol.LIMIT_TAIL == 0.025 / 40
    assert pol.limit(22, 4200, upper=True)["passed"] is True
    assert pol.limit(23, 4200, upper=True)["passed"] is False
    assert pol.limit(0, 0, upper=True)["passed"] is None
    assert pol.paired([(None, True)])["difference"] is None
    with pytest.raises(ValueError):
        pol.paired([(1, False)])
    good = {
        "unknown": False,
        "split": False,
        "interval_failure": False,
        "forward": True,
        "reverse": True,
    }
    rows = [("retained", good)] * 1000
    assert pol.envelope(rows, incomplete=False)["status"] == "met"
    assert pol.envelope(rows, incomplete=True)["status"] == "unevaluable"
    for extra in (
        ("unavailable", good),
        ("failed", dict(good, unknown=True)),
        ("retained", dict(good, unknown=True, split=None)),
    ):
        assert pol.envelope(rows + [extra], incomplete=False)["status"] == "unevaluable"
    assert (
        pol.envelope([("failed", good)] * 1000, incomplete=False)["status"]
        == "unevaluable"
    )
    assert (
        pol.envelope(rows + [("failed", good)] * 1100, incomplete=False)["status"]
        == "not_met"
    )


def test_integrity_and_replay(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (5, 6, 76))
    pilot = tmp_path / "pilot"
    out = tmp_path / "out"
    seal = panel.seal_pilots(pilot)
    assert panel.seal_pilots(pilot, verify=True) == seal
    with pytest.raises(FileExistsError):
        panel.seal_pilots(pilot)
    with monkeypatch.context() as m:
        m.setattr(a, "target", forbid)
        with pytest.raises(ValueError, match="wrong seal"):
            panel.evaluate(pilot, "0" * 64, out)
        m.setattr(panel, "inputs", lambda: {})
        with pytest.raises(ValueError, match="live input"):
            panel.evaluate(pilot, seal, out)
        assert not out.exists()
    manifest = panel.evaluate(pilot, seal, out)
    assert panel.evaluate(pilot, seal, out, verify=True) == manifest
    monkeypatch.setattr(a, "pilot", forbid)
    monkeypatch.setattr(a, "target", forbid)
    monkeypatch.setattr(panel, "inputs", forbid)
    result = panel.retally(pilot, seal, out, manifest)
    assert result["primary"]["status"] == "unevaluable"
    assert result["observations"] == {"history": 288, "blanks": 36, "targets": 27}
    assert result["prefix_exceptions"]["reverse-d160/separation_covered/miss"] == 1
    assert result["unique"]["SS"]["all_ids"]["blank_reads"] == 12
    with pytest.raises(ValueError, match="manifest"):
        panel.retally(pilot, seal, out, "0" * 64)
    with (out / "summary.json").open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="manifest"):
        panel.retally(pilot, seal, out, manifest)


def test_resealed_invalid_choice_blocks_before_first_draw(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (3, 4))
    pilot = tmp_path / "pilot"
    panel.seal_pilots(pilot)
    lock, table, stamp = (pilot / name for name in panel.PILOT)
    lines = gzip.decompress(table.read_bytes()).splitlines(keepends=True)
    r = json.loads(lines[-1])
    r["blanks"]["IS"]["decision"]["choice"] = "altered"
    lines[-1] = panel.archive.canonical(r) + b"\n"
    data = gzip.compress(b"".join(lines))
    table.write_bytes(data)
    seal = panel._seal(lock.read_bytes(), data)
    stamp.write_bytes(seal)
    monkeypatch.setattr(a, "target", forbid)
    with pytest.raises(ValueError, match="choice"):
        panel.evaluate(pilot, panel.archive.digest(seal), tmp_path / "out")


def test_common_support_does_not_select_on_labels(dev):
    p, e = dev
    rows = []
    for i in range(8):
        r = deepcopy(analysis._cases(p, e))
        r["group"]["plus"] = {
            "history": "at_risk",
            "group": "retained" if i < 6 else "failed",
            "incomplete": False,
        }
        r["target"]["plus"]["split"] = i in (0, 1, 5, 6)
        for arm, kept in zip(
            pol.ARMS, ({0, 2, 3, 4}, {1, 5}, {0, 1, 5}, set()), strict=True
        ):
            live = "retained" if i in kept or i >= 6 else "failed"
            r["live"][arm]["plus"] = live
            r["decision"][arm]["fixed"]["plus"] = live if i < 6 else "failed"
        rows.append(r)
    side = analysis._side(rows, "plus")
    assert side["risk"] == 8 and side["prior"]["n"] == 6
    diff = side["arms"]["IS"]["comparison"]
    assert diff["error"] == dict(
        n=6, both=0, neither=3, ss_only=1, other_only=2, unknown=0, difference=1 / 6
    )
    assert diff["blank"]["difference"] == -2 / 6
    assert side["arms"]["IS"]["risk_screen"]["outside"]["split"] == 2
    assert side["error_interaction"] == -4 / 6
    assert [b["error"]["n"] for b in side["halves"]] == [4, 2]
    rows[0]["target"]["plus"]["split"] = None
    rows[0]["target"]["plus"]["unknown"] = True
    side = analysis._side(rows, "plus")
    assert side["error_interaction"] is None
    assert side["arms"]["II"]["status"] == "unevaluable"
