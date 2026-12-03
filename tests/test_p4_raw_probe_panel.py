"""Exercise acquisition pairing and range admission on a development cohort."""

from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_raw_probe import panel  # noqa: E402


SIGMAS = (0.0, 1e-9, 1e-7, 1e-5, 1e-4, 1e-3)
MODES = ("nominal", "witness-offset", "shared-offset")
FIXTURES = (
    "double",
    "pair-d080",
    "pair-d160",
    "reverse-d160",
    "zero",
    "dipole",
    "cubic",
)
HYPOTHESES = ("F2", "F4")


@pytest.fixture(scope="module")
def rows():
    return panel.cohort_rows(11)


def test_one_cohort_contains_all_paired_conditions(rows):
    keys = [(r["sigma"], r["mode"], r["fixture"], r["hypothesis"]) for r in rows]
    assert len(rows) == len(set(keys)) == 252
    assert set(keys) == set(product(SIGMAS, MODES, FIXTURES, HYPOTHESES))
    assert {r["cohort"] for r in rows} == {11}

    evaluation_hashes = defaultdict(set)
    transfer_hashes = defaultdict(set)
    for r in rows:
        evaluation_hashes[r["sigma"], r["fixture"], r["hypothesis"]].add(
            r["evaluation_sha256"]
        )
        transfer_hashes[r["sigma"], r["mode"], r["hypothesis"]].add(r["transfer_seal"])
    assert len(evaluation_hashes) == 6 * 7 * 2
    assert len(transfer_hashes) == 6 * 3 * 2
    assert all(
        len(group) == 1 and len(next(iter(group))) == 64
        for group in evaluation_hashes.values()
    )
    assert all(
        len(group) == 1 and len(next(iter(group))) == 64
        for group in transfer_hashes.values()
    )


def test_zero_noise_nominal_controls_recover_expected_alternatives(rows):
    nominal = [r for r in rows if r["mode"] == "nominal" and r["sigma"] == 0]
    assert len(nominal) == 14
    for r in nominal:
        assert r["transfer_passed"] is True
        assert len(r["readout_seal"]) == 64
        if r["fixture"] in ("double", "pair-d080", "pair-d160", "reverse-d160"):
            assert r["center_covered"] is r["separation_covered"] is True
            if r["fixture"] == "double":
                assert r["status"] == "one_not_excluded"
            else:
                assert r["status"] == "two_required_in_family"
        else:
            assert r["center_covered"] is r["separation_covered"] is None
            assert r["separation_lower"] is r["separation_upper"] is None
            if r["fixture"] == "zero":
                assert r["status"] == "zero_not_excluded"


def test_transfer_failures_withhold_every_interval_and_range_score(rows):
    misplaced = [r for r in rows if r["mode"] == "witness-offset" and r["sigma"] == 0]
    assert len(misplaced) == 14 and all(
        r["transfer_passed"] is False for r in misplaced
    )
    for r in rows:
        if r["transfer_passed"] is False:
            for key in (
                "center_radius",
                "separation_lower",
                "separation_upper",
                "readout_seal",
                "center_covered",
                "separation_covered",
            ):
                assert r[key] is None, key


def test_shared_offset_exercises_transfer_blind_spot(rows):
    selected = [
        r
        for r in rows
        if r["mode"] == "shared-offset" and r["sigma"] == 0 and r["fixture"] == "double"
    ]
    assert len(selected) == 2
    for r in selected:
        assert r["transfer_passed"] is True
        assert r["status"] == "two_required_in_family"
        assert r["center_covered"] is True
        assert r["separation_covered"] is False


def test_summary_counts_available_truth_scores_within_each_condition(rows):
    # Development IDs exercise the grouping across independent cohorts.
    combined = rows + panel.cohort_rows(12)
    summary = panel.summarize(combined)
    assert summary["paired_rows"] == len(combined) == 504
    fields = ("sigma", "mode", "fixture", "hypothesis")
    grouped = defaultdict(list)
    for r in combined:
        grouped[tuple(r[key] for key in fields)].append(r)
    cells = summary["cells"]
    assert len(cells) == len(grouped) == 252
    assert {tuple(c[key] for key in fields) for c in cells} == set(grouped)
    for c in cells:
        group = grouped[tuple(c[key] for key in fields)]
        assert c["cohorts"] == len({r["cohort"] for r in group}) == 2
        assert sum(c["statuses"].values()) == c["cohorts"]
        assert c["ranges"] == sum(r["center_covered"] is not None for r in group)
        assert c["center_misses"] == sum(r["center_covered"] is False for r in group)
        assert c["separation_misses"] == sum(
            r["separation_covered"] is False for r in group
        )
        assert c["max_error_radius_ratio"] == max(
            r["max_error_radius_ratio"] for r in group
        )
