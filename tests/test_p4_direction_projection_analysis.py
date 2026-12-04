"""Literal outcome and sign labels only; not an acquisition."""

from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_direction_projection import analysis as a  # noqa: E402


def panel(gains=12, losses=12):
    fcs, rr = [], []
    events = ["gain"] * gains + ["loss"] * losses + ["both", "neither"]
    for c, event in enumerate(events):
        for f in a.blind.FIXTURES:
            token = f"{c}/{f}"
            fc = {"token": token}
            for m in a.METHODS:
                fc[m] = {
                    st: {"robust": "abstain", "point": "abstain", "reason": "mock"}
                    for st in a.blind.DIRECTIONS
                }
            fcs.append(fc)
            for st in a.blind.STATES:
                two = event in (
                    ("loss", "both") if st == "nominal" else ("gain", "both")
                )
                x, y = a.blind._vector(st)
                zero = f == "zero"
                status = (
                    a.blind.frontier.ZERO
                    if zero
                    else a.blind.frontier.TWO
                    if f in a.blind.PAIRS.values() and two
                    else a.blind.frontier.ONE
                )
                rr.append(
                    {
                        "cohort": c,
                        "fixture": f,
                        "token": token,
                        "state": st,
                        "theta": 0.5,
                        "bx": x,
                        "by": y,
                        "external_ok": True,
                        "site_ok": True,
                        "external_status": status,
                        "status": status,
                        "lower": None
                        if zero
                        else 0.02
                        if status == a.blind.frontier.TWO
                        else 0,
                        "upper": None if zero else 0.20,
                        "center_covered": None if zero else True,
                        "separation_covered": None if zero else True,
                        "roles_covered": dict.fromkeys(a.blind.frontier.ROLES, True),
                        "zero_diagnostic": (
                            {
                                "reason": "zero-inside-coefficient-outer-disks",
                                "coefficient_margins": [0.0] * 6,
                            }
                            if zero
                            else None
                        ),
                    }
                )
    return fcs, rr, range(len(events))


def call(fcs, cohort, method, label):
    r = next(x for x in fcs if x["token"] == f"{cohort}/pair-d160")
    r[method]["plus"].update(robust=label, point=label)


def test_absolute_vs_comparative_with_abstentions_and_unchanged():
    fcs, rows, ids = panel()
    for c in range(7):
        call(fcs, c, "legacy", "gain")
        call(fcs, c, "projected", "gain")
    call(fcs, 7, "legacy", "loss")  # wrong gain removed
    call(fcs, 12, "legacy", "gain")  # wrong loss becomes correct
    for c in (12, 24, 25):  # the latter two are not switches
        call(fcs, c, "projected", "loss")
    out = a.summarize(fcs, rows, cohorts=ids)
    assert out == a.summarize(reversed(fcs), reversed(rows), cohorts=reversed(ids))
    p = out["primary"]
    paired = p["paired"]
    assert p["transitions"] == {"gain": 12, "loss": 12, "both": 1, "neither": 1}
    assert p["legacy"]["status"] == p["projected"]["status"] == "not_supported"
    assert (
        paired["comparative_status"] == "supported"
        and paired["any_projected_correct_loss"]
    )
    assert paired["wrong_direction_calls"] == {"legacy": 2, "projected": 0}
    assert paired["switches"]["loss"] == dict(
        newly_correct=1, lost_correct=0, newly_wrong=0, removed_wrong=1
    )
    assert paired["switches"]["gain"]["removed_wrong"] == 1
    for event in ("both", "neither"):
        assert paired["by_event_legacy_projected"][event]["abstain"]["loss"] == 1
    assert out["directional_forecast_count"] == 26 * 16
    assert out["zero"]["rows"] == 26 * 3
    assert (
        out["secondary"]["projected"]["plus_forward_two"]["transitions"]
        == p["transitions"]
    )


def test_more_wrong_calls_fails_comparison_even_if_absolute_passes():
    fcs, rr, ids = panel()
    for c in range(7):
        call(fcs, c, "projected", "gain")
    for c in range(12, 19):
        call(fcs, c, "projected", "loss")
    call(fcs, 10, "projected", "loss")
    p = a.summarize(fcs, rr, cohorts=ids)["primary"]
    assert p["projected"]["status"] == "supported"
    assert p["paired"]["wrong_direction_calls"] == {"legacy": 0, "projected": 1}
    assert p["paired"]["comparative_status"] == "not_supported"


def test_comparison_needs_net_additional_correct_losses_and_counts_lost_calls():
    fc, rr, ids = panel()
    call(fc, 12, "legacy", "loss")
    call(fc, 13, "projected", "loss")
    p = a.summarize(fc, rr, cohorts=ids)["primary"]["paired"]
    assert (
        p["any_projected_correct_loss"] and p["comparative_status"] == "not_supported"
    )
    assert (
        p["switches"]["loss"]["lost_correct"]
        == p["switches"]["loss"]["newly_correct"]
        == 1
    )


@pytest.mark.parametrize("gains,losses", [(11, 12), (12, 11), (12, 0)])
def test_too_few_events_never_passes(gains, losses):
    fc, rr, ids = panel(gains, losses)
    if losses:
        call(fc, gains, "projected", "loss")
    p = a.summarize(fc, rr, cohorts=ids)["primary"]
    assert (
        p["legacy"]["status"]
        == p["projected"]["status"]
        == p["paired"]["comparative_status"]
        == "unevaluable"
    )
    assert p["paired"]["any_projected_correct_loss"] == bool(losses)


def test_zero_failure_not_misclassified_as_a_pair_loss():
    fc, rr, ids = panel(0, 0)
    # The first cohort's still-present pair becomes a joint loss solely due to zero.
    z = next(
        r
        for r in rr
        if r["cohort"] == 0 and r["state"] == "plus" and r["fixture"] == "zero"
    )
    z.update(
        external_status="curvature_unresolved",
        status="curvature_unresolved",
        zero_diagnostic={
            "reason": a.blind.ACTIVE,
            "coefficient_margins": [-1, 0, 0, 0, 0, 0],
        },
    )
    call(fc, 0, "projected", "loss")
    out = a.summarize(fc, rr, cohorts=ids)
    assert out["primary"]["transitions"]["loss"] == 1
    assert out["secondary"]["projected"]["plus_forward_two"]["transitions"]["loss"] == 0
    assert out["zero"]["negative_coefficient_patterns_by_state_reason"]["plus"][
        a.blind.ACTIVE
    ] == {"c": 1}


@pytest.mark.parametrize(
    "issue",
    [
        "duplicate",
        "missing_method",
        "bad_label",
        "missing_row",
        "stolen_token",
        "absent_cohort",
    ],
)
def test_incomplete_or_mismatched_fails_closed(issue):
    fc, rr, ids = panel(1, 1)
    if issue == "duplicate":
        fc.append(deepcopy(fc[0]))
    elif issue == "missing_method":
        del fc[0]["legacy"]
    elif issue == "bad_label":
        fc[0]["projected"]["plus"]["robust"] = "maybe"
    elif issue == "missing_row":
        rr.pop()
    elif issue == "stolen_token":
        rr[0]["token"] = rr[-1]["token"]
    elif issue == "absent_cohort":
        ids = range(len(ids) + 1)
    with pytest.raises(ValueError):
        a.summarize(fc, rr, cohorts=ids)
