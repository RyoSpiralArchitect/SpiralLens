"""Development-cohort checks for paired radius policies and subject-off admission."""

from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_precision_calibration import panel  # noqa: E402


SIGMAS = (0, 1e-5, 2e-5, 4e-5, 6e-5, 8e-5, 1e-4, 1e-3)
MODES = ("nominal", "calibration-offset", "off-follows-offset")
FIXTURES = (
    "double",
    "pair-d080",
    "pair-d120",
    "pair-d160",
    "reverse-d160",
    "zero",
    "dipole",
    "cubic",
)
POLICIES = ("baseline", "sharp")
GATES = ("external", "site")
ROLES = {"ref", "witness", "diagonal", "on", "off"}


@pytest.fixture(scope="module")
def rows():
    return panel.cohort_rows(9)


def test_all_paired_combinations_appear_once(rows):
    fields = ("sigma", "mode", "fixture", "h", "policy", "gate")
    keys = [tuple(row[field] for field in fields) for row in rows]
    assert len(keys) == len(set(keys)) == 1536
    assert set(keys) == set(
        product(SIGMAS, MODES, FIXTURES, ("F2", "F4"), POLICIES, GATES)
    )
    assert {r["cohort"] for r in rows} == {9}


def test_both_readers_and_policies_reuse_same_acquisitions(rows):
    on, off = defaultdict(set), defaultdict(set)
    for r in rows:
        on[r["sigma"], r["fixture"]].add(r["on_hash"])
        off[r["sigma"], r["mode"]].add(r["off_hash"])
    for digest_set in (*on.values(), *off.values()):
        assert len(digest_set) == 1
        assert len(next(iter(digest_set))) == 64
    for sigma in SIGMAS:
        assert off[sigma, "calibration-offset"] == off[sigma, "nominal"]
        assert off[sigma, "off-follows-offset"] != off[sigma, "nominal"]
    assert all(
        on[sigma, "zero"] != off[sigma, "nominal"] for sigma in SIGMAS if sigma > 0
    )


def test_f2_calibration_results_equal_on_every_paired_comparison(rows):
    comparisons = defaultdict(dict)
    for r in rows:
        if r["h"] == "F2":
            key = r["sigma"], r["mode"], r["fixture"], r["gate"]
            comparisons[key][r["policy"]] = r
    for by_policy in comparisons.values():
        for field in (
            "status",
            "lower",
            "upper",
            "center_covered",
            "separation_covered",
            "external_ok",
            "site_ok",
            "roles_covered",
            "max_ratio",
        ):
            assert by_policy["baseline"][field] == by_policy["sharp"][field], field


def test_gates_withhold_root_scores_and_preserve_all_noise_checks(rows):
    for r in rows:
        assert set(r["roles_covered"]) == ROLES
        assert all(type(v) is bool for v in r["roles_covered"].values())
        assert r["max_ratio"] >= 0
        ok = r["external_ok"] and (r["gate"] == "external" or r["site_ok"])
        if ok:
            assert len(r["readout_seal"]) == 64
        else:
            assert all(
                r[key] is None
                for key in (
                    "readout_seal",
                    "lower",
                    "upper",
                    "center_covered",
                    "separation_covered",
                )
            )


def test_clean_nominal_controls_preserve_single_pair_and_zero(rows):
    selected = [r for r in rows if r["sigma"] == 0 and r["mode"] == "nominal"]
    assert len(selected) == 64
    for r in selected:
        assert r["external_ok"] is True and r["site_ok"] is True
        assert all(r["roles_covered"].values())
        name = r["fixture"]
        if name == "double" or name.startswith(("pair-", "reverse-")):
            expected = (
                "one_not_excluded" if name == "double" else "two_required_in_family"
            )
            assert r["status"] == expected
            assert r["center_covered"] is r["separation_covered"] is True
        else:
            assert r["lower"] is r["upper"] is None
            assert (
                r["status"]
                == {
                    "zero": "zero_not_excluded",
                    "dipole": "out_of_family",
                    "cubic": "observation_model_mismatch",
                }[name]
            )


def test_subject_off_veto_and_common_shift_blind_spot(rows):
    controls = [
        r
        for r in rows
        if r["sigma"] == 0 and r["fixture"] == "double" and r["mode"] != "nominal"
    ]
    assert len(controls) == 16
    for r in controls:
        off_shifted = r["mode"] == "off-follows-offset"
        assert r["external_ok"] is True
        assert r["site_ok"] is off_shifted
        if r["gate"] == "external" or off_shifted:
            assert r["status"] == "two_required_in_family"
            assert r["lower"] > 0
            assert r["center_covered"] is True and r["separation_covered"] is False
        else:
            assert r["readout_seal"] is None
