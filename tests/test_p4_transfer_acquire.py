"""Acquisition checks on a development seed outside the registered campaign."""

from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_precision_calibration import panel as base  # noqa: E402
from p4_transfer_frontier import acquire as trial  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    return trial.cohort_rows(9)


def test_unique_physical_states_exactly_once(rows):
    sigmas = tuple(t * 1.0 / 1_000_000 for t in range(40, 81, 5))
    states = {(0, 0)} | set(product((1, 2, 4, 8, 16, 32), range(5)))
    fixtures = {"double", "zero", "pair-d160", "reverse-d160"}
    expected = {(s, a, f, g) for s, (a, f), g in product(sigmas, states, fixtures)}
    keys = [(r["sigma"], r["amp"], r["follow"], r["fixture"]) for r in rows]
    assert len(keys) == 1116 == len(set(keys))
    assert set(keys) == expected
    assert {r["cohort"] for r in rows} == {9}


def test_channel_reuse_and_external_comparator_are_paired(rows):
    on, off, calibration, comparator, gates = (defaultdict(set) for _ in range(5))
    for r in rows:
        s, a, f, g = (r[k] for k in ("sigma", "amp", "follow", "fixture"))
        on[s, g].add(r["on_hash"])
        off[s, a * f].add(r["off_hash"])
        calibration[s, a].add(tuple(r["background_hashes"]))
        comparator[s, a, g].add((r["external_status"], r["external_readout_seal"]))
        gates[s, a, f].add(
            (r["external_seal"], r["site_seal"], r["external_ok"], r["site_ok"])
        )
    for mapping in (on, off, calibration, comparator, gates):
        assert all(len(values) == 1 for values in mapping.values())
    assert all(len(set(next(iter(hashes)))) == 3 for hashes in calibration.values())
    for s in trial.SIGMAS:
        assert len({next(iter(off[k])) for k in off if k[0] == s}) == sum(
            k[0] == s for k in off
        )
        assert on[s, "zero"] != off[s, 0]


def test_reconstruct_one_partial_follow_from_raw_coordinates(rows):
    # Build one row without using the successor's coordinate, noise or inference helpers.
    sigma = 5.5e-5
    matches = [
        r
        for r in rows
        if (r["sigma"], r["amp"], r["follow"], r["fixture"])
        == (sigma, 2, 3, "pair-d160")
    ]
    (r,) = matches
    raw = base.raw
    coords = (raw.CROSS, raw.CROSS, raw.transfer.COORDS, base.site.COORDS)
    shift = 5e-4 * np.array([np.cos(np.pi / 7), np.sin(np.pi / 7)])
    backgrounds = []
    for i, positions, fraction in zip(
        (0, 1, 2, 4), coords, (1 / 16, 1 / 16, 1 / 16, 3 / 64), strict=True
    ):
        clean = raw.parent.predecessor.prior.background_probes(
            positions + shift * fraction
        )
        n = np.random.default_rng(np.random.SeedSequence([20261204, 9, i])).normal(
            size=clean.shape
        )
        backgrounds.append(base.acquire((clean, raw.measure(clean)), n, sigma))
    geom = raw.parent.predecessor.geometry(9, "pair-d160")
    observation = raw.parent.predecessor.observe(base.k.SUPPORT, geom, 0.10)
    noise = np.random.default_rng(np.random.SeedSequence([20261204, 9, 3])).normal(
        size=(25, 128, 3)
    )
    on = base.acquire(observation, noise, sigma)
    ref, budget, wf, external, site = base.checks(backgrounds, "sharp", "F4")
    assert r["external_ok"] == external["supported"]
    assert r["site_ok"] == site["supported"]
    assert r["external_seal"] == external["transfer_seal_sha256"]
    assert r["site_seal"] == site["site_seal_sha256"]
    assert r["budget_seal"] == budget["budget_seal_sha256"]
    assert r["background_hashes"] == [b.digest for b in backgrounds[:3]]
    assert r["off_hash"] == backgrounds[3].digest
    assert r["on_hash"] == on.digest
    readout = base.k.infer(on.values["F4"], ref, budget, on.bounds["sharp"]["F4"])
    assert r["external_readout_seal"] == readout["readout_seal_sha256"]
    assert r["external_status"] == readout["status"]
    if external["supported"] and site["supported"]:
        score = raw.parent.score(
            readout,
            geom,
            ref,
            np.asarray(wf["coefficients"]),
            np.asarray(wf["radii"]),
            witness_consumed=True,
        )
        assert r["center_covered"] is score["center_covered"]
        assert r["separation_covered"] is score["separation_covered"]


def test_veto_keeps_external_counterfactual_but_withholds_root_score(rows):
    # The two end states have the same subject-on sample and the same calibration.
    same_external = [
        r for r in rows if (r["sigma"], r["amp"], r["fixture"]) == (4e-5, 32, "double")
    ]
    arm = {r["follow"]: r for r in same_external}
    assert arm[0]["status"] == "site_transfer_mismatch"
    assert arm[4]["status"] == arm[0]["external_status"] == "two_required_in_family"
    assert arm[4]["separation_covered"] is False
    for r in rows:
        assert set(r["roles_covered"]) == {"ref", "witness", "diagonal", "on", "off"}
        assert all(type(value) is bool for value in r["roles_covered"].values())
        if not (r["external_ok"] and r["site_ok"]):
            assert all(
                r[k] is None
                for k in (
                    "readout_seal",
                    "lower",
                    "upper",
                    "center_radius",
                    "center_covered",
                    "separation_covered",
                )
            )
        else:
            assert r["external_status"] == r["status"]
            assert r["external_readout_seal"] == r["readout_seal"]
            if r["fixture"] == "zero":
                assert r["center_covered"] is r["separation_covered"] is None
            elif r["lower"] is not None:
                sep = 0.0 if r["fixture"] == "double" else 0.16
                assert r["separation_covered"] is (r["lower"] <= sep <= r["upper"])
