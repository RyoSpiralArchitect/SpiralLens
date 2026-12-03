from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_precision_calibration.analysis import ROLES, summarize  # noqa: E402


def fixture_rows():
    rows = []
    for c, f, h, p, g in product(
        (1, 2),
        ("pair-d080", "double"),
        ("F2", "F4"),
        ("baseline", "sharp"),
        ("external", "site"),
    ):
        site = not (c == 2 and h == "F4" and p == "sharp")
        veto = g == "site" and not site
        two = f == "pair-d080" and p == "sharp" and h == "F4" and not veto
        status = (
            "site_transfer_mismatch"
            if veto
            else "two_required_in_family"
            if two
            else "one_not_excluded"
        )
        scores = {role: True for role in ROLES}
        if c == 2 and f == "pair-d080" and h == "F4" and p == "sharp":
            scores["off"] = False
        rows.append(
            dict(
                cohort=c,
                sigma=1e-5,
                mode="nominal",
                fixture=f,
                h=h,
                policy=p,
                gate=g,
                status=status,
                external_ok=True,
                site_ok=site,
                lower=None if veto else 0.04 if two else 0,
                upper=None if veto else 0.10 if two else 0.20,
                center_covered=None if veto else True,
                separation_covered=None if veto else True,
                readout_seal=None if veto else "readout",
                roles_covered=scores,
                max_ratio=0.25,
            )
        )
    return rows


def test_paired_transitions_and_denominators():
    summary = summarize(iter(fixture_rows()))
    assert summary["row_count"] == 32
    assert summary["cohort_count"] == 2
    site = next(c for c in summary["primary"] if c["gate"] == "site")
    assert [site[k] for k in ("neither_two", "newly_two", "lost_two", "both_two")] == [
        1,
        1,
        0,
        0,
    ]
    assert [
        site[k] for k in ("baseline_available", "sharp_available", "jointly_available")
    ] == [2, 1, 1]
    assert site["baseline_median_width"] == pytest.approx(0.2)
    assert site["sharp_median_width"] == pytest.approx(0.06)
    cell = next(
        c
        for c in summary["cells"]
        if (c["fixture"], c["h"], c["policy"], c["gate"])
        == ("pair-d080", "F4", "sharp", "site")
    )
    assert cell["cohorts"] == 2
    assert cell["available"] == cell["center_scored"] == cell["separation_scored"] == 1
    assert cell["separation_misses"] == cell["center_misses"] == 0
    assert cell["false_splits"] is None


def test_transfer_and_joint_coverage_deduplicate_rows_and_keep_vetoed_misses():
    summary = summarize(fixture_rows())
    transfer = next(
        c for c in summary["transfers"] if c["h"] == "F4" and c["policy"] == "sharp"
    )
    assert {
        k: transfer[k] for k in ("cohorts", "external_pass", "site_pass", "both_pass")
    } == {"cohorts": 2, "external_pass": 2, "site_pass": 1, "both_pass": 1}
    coverage = next(
        c
        for c in summary["role_coverage"]
        if c["fixture"] == "pair-d080" and c["policy"] == "sharp"
    )
    assert coverage["cohorts"] == 2
    assert coverage["jointly_covered"] == 1
    assert coverage["role_misses"] == {k: int(k == "off") for k in ROLES}
    assert summary["f2_identity"] == {"matched": 8, "different": 0}


def test_f2_identity_retains_disagreement():
    rows = fixture_rows()
    next(r for r in rows if r["h"] == "F2" and r["policy"] == "sharp")[
        "readout_seal"
    ] = "different"
    assert summarize(rows)["f2_identity"] == {"matched": 8, "different": 1}


@pytest.mark.parametrize(
    "malformation",
    ["duplicate", "incomplete", "interval", "role", "source", "finite", "veto"],
)
def test_malformed_or_unmatched_pairs_rejected(malformation):
    rows = fixture_rows()
    if malformation == "duplicate":
        rows.append(rows[0])
    elif malformation == "incomplete":
        rows.pop()
    elif malformation == "interval":
        rows[0]["upper"] = None
    elif malformation == "role":
        rows[1]["roles_covered"]["off"] = False
    elif malformation == "source":
        rows[0]["site_ok"] = False
    elif malformation == "finite":
        rows[0]["max_ratio"] = float("nan")
    else:
        next(r for r in rows if r["status"] == "site_transfer_mismatch")[
            "readout_seal"
        ] = "inference"
    with pytest.raises(ValueError):
        summarize(rows)
