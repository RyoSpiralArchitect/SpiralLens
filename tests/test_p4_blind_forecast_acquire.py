"""The development cohort is outside the registered blind run."""

from itertools import product
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_blind_forecast import acquire as trial  # noqa: E402
from p4_precision_calibration import panel as parent  # noqa: E402

DEV = 9


@pytest.fixture(scope="module")
def rows():
    return trial.pilot_rows(DEV), trial.evaluation_rows(DEV)


def test_subjects_are_paired_but_stages_share_no_observations(rows):
    pilots, ev = rows
    tokens = [r["token"] for r in pilots]
    assert len(tokens) == len(set(tokens)) == 4 and tokens == sorted(tokens)
    assert [(r["state"], r["fixture"]) for r in ev] == list(
        product(trial.STATES, trial.FIXTURES)
    )
    assert set(tokens) == {r["token"] for r in ev}
    assert all(trial.token(DEV, r["fixture"]) == r["token"] for r in ev)
    assert len({r["theta"] for r in ev}) == 1
    for state in trial.STATES:
        arm = [r for r in ev if r["state"] == state]
        assert {complex(r["bx"], r["by"]) for r in arm} == {trial.command(state)}
        assert len({tuple(r["background_hashes"]) for r in arm}) == 1
        assert len({r["off_hash"] for r in arm}) == 1
    for pilot in pilots:
        assert set(pilot) == {"pilot", "token", "measurement_receipt"}
        assert set(pilot["pilot"]) == trial.predict.FIELDS
        receipt = pilot["measurement_receipt"]
        subject = [r for r in ev if r["token"] == pilot["token"]]
        assert len({r["on_hash"] for r in subject}) == 1
        assert receipt["on_hash"] != subject[0]["on_hash"]
        assert len({r["off_hash"] for r in subject}) == 3
        for row in subject:
            assert receipt["off_hash"] != row["off_hash"]
            assert all(
                a != b
                for a, b in zip(
                    receipt["background_hashes"], row["background_hashes"], strict=True
                )
            )


@pytest.mark.parametrize("stage", [0, 1])
def test_independently_rebuilt_base_acquisitions_and_shift(rows, stage):
    pilots, ev = rows
    fixture = "reverse-d160"
    state = "minus" if stage else "nominal"
    if stage:
        (receipt,) = [r for r in ev if r["fixture"] == fixture and r["state"] == state]
    else:
        (p,) = [r for r in pilots if r["token"] == trial.token(DEV, fixture)]
        receipt = p["measurement_receipt"]
    phi = np.pi / 7
    disp = -125e-6 * np.array([np.cos(phi), np.sin(phi)]) if stage else np.zeros(2)
    checks = []
    hashes = []
    for i, coords in zip(
        (0, 1, 2, 4),
        (
            parent.raw.CROSS,
            parent.raw.CROSS,
            parent.raw.transfer.COORDS,
            parent.site.COORDS,
        ),
        strict=True,
    ):
        clean = parent.raw.parent.predecessor.prior.background_probes(coords + disp)
        draw = np.random.default_rng(np.random.SeedSequence([20261206, DEV, stage, i]))
        measured = parent.acquire(
            (clean, parent.raw.measure(clean)), draw.normal(size=clean.shape), 60e-6
        )
        hashes.append(measured.digest)
        checks.append(measured)
    assert (
        receipt["background_hashes"] == hashes[:3] and receipt["off_hash"] == hashes[3]
    )
    geom = parent.raw.parent.predecessor.geometry(DEV, fixture)
    clean = parent.raw.parent.predecessor.observe(parent.k.SUPPORT, geom, 0.10)
    draw = np.random.default_rng(np.random.SeedSequence([20261206, DEV, stage, 3]))
    on = parent.acquire(clean, draw.normal(size=clean[0].shape), 60e-6)
    assert receipt["on_hash"] == on.digest
    ref, budget, _, external, site = parent.checks(checks, "sharp", "F4")
    assert (receipt["external_ok"], receipt["site_ok"]) == (
        external["supported"],
        site["supported"],
    )
    assert external["supported"] and site["supported"]
    readout = parent.k.infer(on.values["F4"], ref, budget, on.bounds["sharp"]["F4"])
    assert receipt["readout_seal"] == readout["readout_seal_sha256"]
    if not stage:
        assert p["pilot"] == trial.predict.extract_readout(readout)


def test_pilot_never_executes_truth_score_or_clean_comparison(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("a pilot cannot call the scoring/comparison pipeline")

    monkeypatch.setattr(parent, "acquire", forbidden)
    monkeypatch.setattr(parent.raw.parent, "score", forbidden)
    monkeypatch.setattr(trial.frontier, "_counterfactual", forbidden)
    assert len(trial.pilot_rows(DEV)) == 4


def test_zero_control_diagnostics_and_signed_outer_disk_convention(rows):
    _, ev = rows
    for r in ev:
        d = r["zero_diagnostic"]
        if r["fixture"] != "zero":
            assert d is None
            continue
        assert d["roles_covered"] == r["roles_covered"]
        assert len(d["heldout_margins"]) == 16 and len(d["coefficient_margins"]) == 6
        assert set(d["curvature_margins"]) == {"A", "B", "C"}
        assert d["heldout_compatible"] == (min(d["heldout_margins"]) >= 0)
        np.testing.assert_array_equal(
            np.subtract(d["heldout_limits"], d["heldout_errors"]), d["heldout_margins"]
        )
        if r["status"] == "zero_not_excluded":
            assert d["reason"] == "zero-inside-coefficient-outer-disks"
            assert (
                min(d["coefficient_margins"]) >= 0
                and min(d["curvature_margins"].values()) >= 0
            )
        if d["reason"] == "active-curvature-not-separated-from-zero":
            assert (
                min(d["coefficient_margins"]) < 0
                and min(d["curvature_margins"].values()) >= 0
            )


@pytest.mark.parametrize("gate", ["external", "site"])
def test_gate_failure_keeps_receipts_and_never_substitutes_zero_margins(
    monkeypatch, gate
):
    mod = parent.raw.transfer if gate == "external" else parent.site
    check = mod.check
    monkeypatch.setattr(
        mod, "check", lambda wf, obs, bounds: check(wf, obs + 1.0, bounds)
    )
    assert all(r["pilot"]["status"] == "withheld" for r in trial.pilot_rows(DEV))
    for r in trial.evaluation_rows(DEV):
        status = (
            "witness_transfer_mismatch"
            if gate == "external"
            else "site_transfer_mismatch"
        )
        assert r["status"] == status and r["readout_seal"] is None
        if r["fixture"] == "zero":
            d = r["zero_diagnostic"]
            assert d["reason"] == status and d["roles_covered"] == r["roles_covered"]
            assert all(
                d[k] is None
                for k in (
                    "coefficient_margins",
                    "curvature_margins",
                    "heldout_errors",
                    "heldout_limits",
                    "heldout_compatible",
                    "heldout_margins",
                )
            )
