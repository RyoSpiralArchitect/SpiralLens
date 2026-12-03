from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_transfer_frontier import analysis as a  # noqa: E402


def setup_rows(monkeypatch, cohorts=(1, 2, 3, 4)):
    monkeypatch.setattr(a, "SIGMAS", (4e-5, 6e-5))
    monkeypatch.setattr(a, "STATES", ((0, 0), (1, 4)))
    rows = []
    for c, s, (amp, follow), f in product(cohorts, a.SIGMAS, a.STATES, a.FIXTURES):
        veto = amp == 1 and c == 2
        ext = a.ONE if f == "double" else a.ZERO if f == "zero" else a.TWO
        if c == 3 and f == "double":
            ext = a.TWO
        status = a.SITE_VETO if veto else ext
        has_range = status in (a.ONE, a.TWO)
        rows.append(
            {
                "cohort": c,
                "sigma": s,
                "amp": amp,
                "follow": follow,
                "fixture": f,
                "external_ok": True,
                "site_ok": not veto,
                "external_status": ext,
                "status": status,
                "lower": (0.05 if ext == a.TWO else 0) if has_range else None,
                "upper": 0.25 if has_range else None,
                "center_covered": True if has_range else None,
                "separation_covered": (
                    not (c == 3 and f == "double" or c == 4 and f == "pair-d160")
                    if has_range
                    else None
                ),
                "roles_covered": {r: not (veto and r == "off") for r in a.ROLES},
            }
        )
    return rows


def test_paired_joint_counts_truth_failures_and_vetoes(monkeypatch):
    rows = setup_rows(monkeypatch)
    summary = a.summarize(iter(rows), cohorts=range(1, 5))
    assert a.summarize(reversed(rows), cohorts=range(4, 0, -1)) == summary
    assert summary["row_count"] == 64 and summary["cohort_count"] == 4
    cell = summary["cells"][1]
    assert (cell["sigma"], cell["amp"], cell["follow"]) == (4e-5, 1, 4)
    assert (
        cell["external_pass"],
        cell["site_pass"],
        cell["admitted"],
        cell["withheld"],
    ) == (4, 3, 3, 1)
    assert (
        cell["single_false_splits"],
        cell["single_retains_one"],
        cell["zero_retained"],
    ) == (1, 2, 3)
    assert (
        cell["forward_two"],
        cell["reverse_two"],
        cell["joint_forward"],
        cell["joint_reverse"],
    ) == (3, 3, 1, 2)
    pair = cell["fixtures"]["pair-d160"]
    assert pair["external_statuses"] == {a.TWO: 4}
    assert pair["statuses"] == {a.SITE_VETO: 1, a.TWO: 3}
    assert pair["intervals"] == pair["center_scored"] == pair["separation_scored"] == 3
    assert (pair["center_misses"], pair["separation_misses"]) == (0, 1)
    assert pair["all_roles_covered"] == cell["all_fixtures_roles_covered"] == 3
    assert pair["role_misses"] == {r: int(r == "off") for r in a.ROLES}
    assert cell["fixtures"]["zero"]["center_scored"] == 0


def test_zero_admission_is_not_a_successful_decision(monkeypatch):
    cell = a.summarize(setup_rows(monkeypatch, (2,)), cohorts=[2])["cells"][1]
    assert cell["admitted"] == 0 and cell["withheld"] == 1
    assert (
        cell["single_false_splits"]
        == cell["single_retains_one"]
        == cell["joint_forward"]
        == 0
    )
    assert cell["fixtures"]["double"]["external_statuses"] == {a.ONE: 1}
    assert cell["fixtures"]["double"]["intervals"] == 0


def test_zero_control_required_independently_of_single_and_pair(monkeypatch):
    rows = setup_rows(monkeypatch, (1,))
    r = next(r for r in rows if r["fixture"] == "zero")
    r["status"] = r["external_status"] = "curvature_unresolved"
    cell = a.summarize(rows, cohorts=[1])["cells"][0]
    assert cell["single_retains_one"] == cell["forward_two"] == 1
    assert cell["joint_forward"] == cell["joint_reverse"] == cell["zero_retained"] == 0


@pytest.mark.parametrize(
    "defect",
    [
        "missing",
        "duplicate",
        "unregistered-cohort",
        "unregistered-state",
        "unregistered-sigma",
        "unknown-fixture",
        "bad-external",
        "bad-combined",
        "leaked-interval",
        "leaked-score",
        "unscored-interval",
        "misleading-lower",
        "nonfinite",
        "shared-transfer",
        "wrong-role",
    ],
)
def test_reject_broken_accounting(monkeypatch, defect):
    rows = setup_rows(monkeypatch)
    r = rows[0]
    vetoed = next(x for x in rows if not x["site_ok"])
    if defect == "missing":
        rows.pop()
    elif defect == "duplicate":
        rows.append(r)
    elif defect == "unregistered-cohort":
        r["cohort"] = 999
    elif defect == "unregistered-state":
        r["follow"] = 1
    elif defect == "unregistered-sigma":
        r["sigma"] = 99
    elif defect == "unknown-fixture":
        r["fixture"] = "other"
    elif defect == "bad-external":
        r["external_ok"] = False
    elif defect == "bad-combined":
        r["status"] = a.SITE_VETO
    elif defect == "leaked-interval":
        vetoed["upper"] = 1
    elif defect == "leaked-score":
        vetoed["center_covered"] = False
    elif defect == "unscored-interval":
        r["center_covered"] = None
    elif defect == "misleading-lower":
        r["lower"] = 0.1
    elif defect == "nonfinite":
        r["upper"] = float("inf")
    elif defect == "shared-transfer":
        r.update(
            external_ok=False,
            external_status=a.EXTERNAL_VETO,
            status=a.EXTERNAL_VETO,
            lower=None,
            upper=None,
            center_covered=None,
            separation_covered=None,
        )
    else:
        r["roles_covered"]["off"] = 1
    with pytest.raises(ValueError):
        a.summarize(rows, cohorts=[1, 2, 3, 4])


@pytest.mark.parametrize("cohorts", [[], [1, 1], [True]])
def test_reject_invalid_expected_cohorts(cohorts):
    with pytest.raises(ValueError):
        a.summarize([], cohorts=cohorts)
