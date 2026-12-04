"""Artificial outcomes only: no campaign geometry, pilot, or evaluation draws."""

from itertools import product
from math import pi
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_blind_forecast import analysis as a  # noqa: E402


def fake(n=26):
    seals, rows = [], []
    for c, f in product(range(n), a.FIXTURES):
        token = f"test-{c}-{f}"
        sign = "gain" if c < 12 else "loss"
        # The last two are unchanged; 7/12 gains correct, 6/12 losses called.
        robust = sign if (c < 7 or 12 <= c < 18) else "abstain"
        seals.append(
            dict(
                token=token,
                plus=dict(point=sign, robust=robust, reason="mock"),
                minus=dict(point="loss", robust="abstain", reason="mock"),
            )
        )
        for st in a.STATES:
            two = (c >= 12 if st == "nominal" else c < 12) if c < 24 else c == 24
            status = (
                a.frontier.ZERO
                if f == "zero"
                else a.frontier.TWO
                if f in a.PAIRS.values() and two
                else a.frontier.ONE
            )
            has = f != "zero"
            x, y = a._vector(st)
            rows.append(
                dict(
                    cohort=c,
                    state=st,
                    fixture=f,
                    token=token,
                    theta=pi / 4,
                    bx=x,
                    by=y,
                    external_ok=True,
                    site_ok=True,
                    external_status=status,
                    status=status,
                    lower=(0.02 if status == a.frontier.TWO else 0) if has else None,
                    upper=0.20 if has else None,
                    center_covered=True if has else None,
                    separation_covered=True if has else None,
                    roles_covered={r: r != "on" or c != 0 for r in a.frontier.ROLES},
                    zero_diagnostic=None
                    if has
                    else dict(
                        reason="zero-inside-coefficient-outer-disks",
                        coefficient_margins=[0.0] * 6,
                    ),
                )
            )
    return seals, rows


def test_switcher_denominators_and_nonrescue():
    ss, rr = fake()
    res = a.summarize(ss, rr, cohorts=range(26))
    assert res == a.summarize(reversed(ss), reversed(rr), cohorts=reversed(range(26)))
    p = res["primary"]
    assert p["status"] == "not_supported" and p["point"]["correct_losses"] == 12
    assert p["transitions"] == dict(gain=12, loss=12, both=1, neither=1)
    assert (p["robust"]["correct_gains"], p["robust"]["abstained_losses"]) == (7, 6)
    assert p["robust"]["by_sign"]["abstain"] == dict(gain=5, loss=6, both=1, neither=1)
    assert res["secondary"]["plus_reverse"]["oracle"]["correct_gains"] == 0
    assert p["oracle"]["correct_gains"] == 12
    assert res["directional_forecast_count"] == 208 and res["row_count"] == 312
    assert res["pilot_calls_by_direction_fixture"]["minus_zero"] == {
        "point": dict(gain=0, loss=26, abstain=0),
        "robust": dict(gain=0, loss=0, abstain=26),
        "robust_abstention_reasons": {"mock": 26},
    }
    assert (
        res["evaluation_by_state"]["plus"]["fixtures"]["pair-d160"]["role_misses"]["on"]
        == 1
    )
    assert res["zero"]["rows"] == 78 and res["zero"]["unresolved_cohort_count"] == 0
    next(x for x in ss if x["token"] == "test-18-pair-d160")["plus"]["robust"] = "loss"
    assert a.summarize(ss, rr)["primary"]["status"] == "supported"


def test_fewer_than_12_gains_or_losses_is_unevaluable():
    assert a.summarize(*fake(23))["primary"]["status"] == "unevaluable"


def test_zero_patterns_veto_and_coverage_impact_joint_metric():
    ss, rr = fake(4)
    for r in rr:
        if r["state"] != "plus":
            continue
        if r["cohort"] == 0 and r["fixture"] == "zero":
            r.update(
                external_status="curvature_unresolved",
                status="curvature_unresolved",
                zero_diagnostic=dict(
                    reason=a.ACTIVE, coefficient_margins=[-0.1, 0, -0.2, 0, 0, 0]
                ),
            )
        if r["cohort"] == 1:
            r.update(
                site_ok=False,
                status=a.frontier.SITE_VETO,
                lower=None,
                upper=None,
                center_covered=None,
                separation_covered=None,
            )
            if r["fixture"] == "zero":
                r["zero_diagnostic"] = dict(
                    reason=a.frontier.SITE_VETO, coefficient_margins=None
                )
        if r["cohort"] == 2 and r["fixture"] == "pair-d160":
            r["center_covered"] = False
    res = a.summarize(ss, rr)
    assert res["primary"]["transitions"] == dict(gain=1, loss=0, neither=3, both=0)
    assert res["secondary"]["plus_reverse"]["transitions"]["gain"] == 2
    assert res["secondary"]["plus_forward_two"]["transitions"]["gain"] == 3
    assert res["evaluation_by_state"]["plus"]["withheld"] == 1
    masks = res["zero"]["negative_coefficient_patterns_by_state_reason"]["plus"]
    assert masks[a.ACTIVE] == {"c+by": 1} and masks[a.frontier.SITE_VETO] == {
        "unavailable": 1
    }
    assert res["zero"]["unresolved_cohort_count"] == 1


@pytest.mark.parametrize(
    "issue",
    [
        "no_cohort",
        "dropped_subject",
        "missing_state",
        "duplicate",
        "duplicate_seal",
        "mismatched_token",
        "invalid_forecast",
        "wrong_vector",
        "different_angle",
        "zero_margin",
        "inconsistent_gate",
    ],
)
def test_incomplete_malformed_or_unmatched_fails(issue):
    ss, rr = fake(2)
    if issue == "no_cohort":
        rr = [r for r in rr if r["cohort"] == 0]
        ss = [s for s in ss if s["token"].startswith("test-0-")]
    elif issue == "dropped_subject":
        ss.pop()
    elif issue == "missing_state":
        rr.pop()
    elif issue == "duplicate":
        rr.append(rr[0])
    elif issue == "duplicate_seal":
        ss.append(ss[0])
    elif issue == "mismatched_token":
        rr[0]["token"] = rr[4]["token"]
    elif issue == "invalid_forecast":
        ss[0]["plus"]["robust"] = "loss"
    elif issue == "wrong_vector":
        rr[1]["bx"] *= -1
    elif issue == "different_angle":
        rr[0]["theta"] *= 0.5
    elif issue == "zero_margin":
        rr[-1]["zero_diagnostic"]["coefficient_margins"][3] = -0.1
    elif issue == "inconsistent_gate":
        rr[0]["site_ok"] = False
    with pytest.raises(ValueError):
        a.summarize(ss, rr, cohorts=range(2))
