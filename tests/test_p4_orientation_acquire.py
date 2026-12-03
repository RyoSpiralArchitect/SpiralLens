"""Development-cohort checks for the paired rotation acquisition."""

from itertools import product
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_orientation import acquire as trial  # noqa: E402
from p4_precision_calibration import panel as parent  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    return trial.cohort_rows(9)


def test_grid_rotation_and_shared_acquisitions(rows):
    states = ("nominal", "lab", *(f"r{j}" for j in range(8)))
    fixtures = ("double", "pair-d160", "reverse-d160", "zero")
    assert [(r["state"], r["fixture"]) for r in rows] == list(product(states, fixtures))
    assert {r["cohort"] for r in rows} == {9}
    # The physical vector does not depend on conjugation, the noise or the control.
    theta = parent.raw.parent.predecessor.geometry(9, "pair-d160")["angle"]
    for s in states:
        arm = [r for r in rows if r["state"] == s]
        displacement = complex(arm[0]["bx"], arm[0]["by"])
        assert all(
            r["theta"] == theta and complex(r["bx"], r["by"]) == displacement
            for r in arm
        )
        if s == "nominal":
            assert displacement == 0
        else:
            phase = np.pi / 7 if s == "lab" else 2 * theta + int(s[1:]) * np.pi / 4
            assert abs(displacement - 0.000125 * np.exp(1j * phase)) < 1e-18
        for key in ("off_hash", "site_seal", "budget_seal", "external_seal"):
            assert len({r[key] for r in arm}) == 1
        assert len({tuple(r["background_hashes"]) for r in arm}) == 1
    for f in fixtures:
        assert len({r["on_hash"] for r in rows if r["fixture"] == f}) == 1
    assert len({r["off_hash"] for r in rows}) == 10


def test_swapping_roots_keeps_physical_direction_and_conjugation_changes_relative_angle():
    theta = 0.41
    for j in range(8):
        b = trial.offset(f"r{j}", theta)
        np.testing.assert_allclose(
            b, trial.offset(f"r{j}", theta + np.pi), atol=1e-18, rtol=0
        )
        z = complex(*b) / 0.000125
        np.testing.assert_allclose(
            z * np.exp(-2j * theta), np.exp(1j * j * np.pi / 4), atol=1e-13
        )
        np.testing.assert_allclose(
            z * np.exp(2j * theta), np.exp(1j * (4 * theta + j * np.pi / 4)), atol=1e-13
        )
    with pytest.raises(ValueError):
        trial.offset("r8", theta)


@pytest.mark.parametrize("state", ["nominal", "lab", "r3"])
def test_independently_rebuild_four_backgrounds_and_subject(state, rows):
    geom = parent.raw.parent.predecessor.geometry(9, "reverse-d160")
    if state == "nominal":
        b = np.zeros(2)
    else:
        phi = np.pi / 7 if state == "lab" else 2 * geom["angle"] + 3 * np.pi / 4
        b = 0.000125 * np.array([np.cos(phi), np.sin(phi)])
    (r,) = [r for r in rows if r["state"] == state and r["fixture"] == "reverse-d160"]
    channels = []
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
        clean = parent.raw.parent.predecessor.prior.background_probes(coords + b)
        noise = np.random.default_rng(np.random.SeedSequence([20261205, 9, i])).normal(
            size=clean.shape
        )
        channels.append(
            parent.acquire((clean, parent.raw.measure(clean)), noise, 60e-6)
        )
    assert r["background_hashes"] == [c.digest for c in channels[:3]]
    assert r["off_hash"] == channels[3].digest
    clean = parent.raw.parent.predecessor.observe(parent.k.SUPPORT, geom, 0.1)
    noise = np.random.default_rng(np.random.SeedSequence([20261205, 9, 3])).normal(
        size=clean[0].shape
    )
    channel = parent.acquire(clean, noise, 60e-6)
    assert r["on_hash"] == channel.digest
    ref, budget, _, external, site = parent.checks(channels, "sharp", "F4")
    assert r["external_seal"] == external["transfer_seal_sha256"]
    assert r["site_seal"] == site["site_seal_sha256"]
    assert r["budget_seal"] == budget["budget_seal_sha256"]
    assert r["roles_covered"] == {
        role: c.error_ratio("sharp", "F4") <= 1.0
        for role, c in zip(
            parent.ROLES, (*channels[:3], channel, channels[3]), strict=True
        )
    }
    assert external["supported"] and site["supported"]
    result = parent.k.infer(
        channel.values["F4"], ref, budget, channel.bounds["sharp"]["F4"]
    )
    assert (
        r["readout_seal"] == r["external_readout_seal"] == result["readout_seal_sha256"]
    )
    assert (
        r["lower"] == result["separation_lower"]
        and r["upper"] == result["separation_upper"]
    )
    assert r["separation_covered"] is (r["lower"] <= 0.16 <= r["upper"])


@pytest.mark.parametrize("which", ["external", "site"])
def test_failed_gate_withholds_scores_without_losing_acquisition(which, monkeypatch):
    mod = parent.raw.transfer if which == "external" else parent.site
    original = mod.check
    monkeypatch.setattr(
        mod,
        "check",
        lambda fit, observed, bounds: original(fit, observed + 1.0, bounds),
    )
    for row in trial.cohort_rows(9):
        assert row["status"] == (
            "witness_transfer_mismatch"
            if which == "external"
            else "site_transfer_mismatch"
        )
        assert (row["external_readout_seal"] is None) == (which == "external")
        assert all(
            row[k] is None
            for k in (
                "lower",
                "upper",
                "center_radius",
                "center_covered",
                "separation_covered",
                "readout_seal",
            )
        )
        assert len(row["roles_covered"]) == 5
