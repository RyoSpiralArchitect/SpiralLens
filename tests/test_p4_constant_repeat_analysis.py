"""Handcrafted coefficients, sign labels and evaluations; no measurements."""

from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_constant_repeat import analysis as a  # noqa: E402


def fake(gains=12, losses=12):
    forecasts, rows = [], []
    events = ["gain"] * gains + ["loss"] * losses + ["both", "neither"]
    for c, event in enumerate(events):
        for f in a.blind.FIXTURES:
            token = a.baseline_acquire.token(c, f)
            arms = {}
            for arm in a.ARMS:
                on, witness = (
                    (1 if arm in ("on4", "both4") else 2),
                    (2 if arm in ("ref4", "both4") else 5),
                )
                reference = witness + 1.01
                rc = on + reference
                arms[arm] = {
                    "budget": dict(
                        on=on,
                        witness=witness,
                        reference=reference,
                        numerical=0.01,
                        disagreement=1,
                        rc=rc,
                    ),
                    "pilot": {"rc": rc},
                    "eligibility": "eligible",
                    **{
                        s: {
                            "robust": "abstain",
                            "point": "abstain",
                            "reason": "literal",
                        }
                        for s in ("plus", "minus")
                    },
                }
            forecasts.append({"token": token, "arms": arms})
            for st in a.blind.STATES:
                x, y = a.blind._vector(st)
                zero = f == "zero"
                two = f in a.blind.PAIRS.values() and event in (
                    ("loss", "both") if st == "nominal" else ("gain", "both")
                )
                status = (
                    a.blind.frontier.ZERO
                    if zero
                    else a.blind.frontier.TWO
                    if two
                    else a.blind.frontier.ONE
                )
                rows.append(
                    dict(
                        token=token,
                        cohort=c,
                        fixture=f,
                        state=st,
                        theta=0.5,
                        bx=x,
                        by=y,
                        external_ok=True,
                        site_ok=True,
                        external_status=status,
                        status=status,
                        lower=None if zero else 0.02 if two else 0,
                        upper=None if zero else 0.20,
                        center_covered=None if zero else True,
                        separation_covered=None if zero else True,
                        roles_covered=dict.fromkeys(a.blind.frontier.ROLES, True),
                        zero_diagnostic={
                            "reason": "zero-inside-coefficient-outer-disks",
                            "coefficient_margins": [0] * 6,
                        }
                        if zero
                        else None,
                    )
                )
    return forecasts, rows, list(range(len(events)))


def select(fc, c):
    return next(
        f["arms"] for f in fc if f["token"] == a.baseline_acquire.token(c, "pair-d160")
    )


def sign(fc, c, arm, label):
    select(fc, c)[arm]["plus"].update(point=label, robust=label)


def test_attribution_does_not_rescue_primary_and_mistakes_and_non_switches_are_separate():
    f, r, ids = fake()
    for c in range(7):
        sign(f, c, "ref4", "gain")
    for c in range(12, 19):
        sign(f, c, "ref4", "loss")
    sign(f, 2, "both4", "loss")  # wrong
    sign(f, 12, "both4", "loss")  # correct
    sign(f, 24, "both4", "loss")  # unchanged; neither correct nor wrong
    out = a.summarize(f, r, cohorts=ids)
    assert out == a.summarize(reversed(f), reversed(r), cohorts=reversed(ids))
    assert out["directional_forecast_count"] == len(ids) * 4 * 2 * 4
    assert out["transitions"] == dict(gain=12, loss=12, both=1, neither=1)
    assert out["primary"]["comparative_status"] == "not_supported"
    assert out["primary"]["any_arm_correct_loss"]
    assert out["primary"]["wrong_direction_calls"] == dict(base=0, both4=1)
    assert out["primary"]["switches"]["gain"]["newly_wrong"] == 1
    assert out["primary"]["by_event_base_arm"]["both"]["abstain"]["loss"] == 1
    assert out["attribution"]["ref4"]["comparative_status"] == "supported"
    assert out["absolute"]["ref4"]["status"] == "supported"
    assert out["absolute"]["base"]["robust"]["abstained_losses"] == 12
    assert (
        out["secondary_by_arm"]["both4"]["plus_forward_two"]["transitions"]
        == out["transitions"]
    )
    assert out["zero"]["rows"] == 3 * len(ids)


def test_component_medians_paired_reductions_and_missingness():
    f, r, ids = fake(1, 0)
    e = select(f, 0)["on4"]
    e.update(budget=None, pilot={"rc": None}, eligibility="withheld")
    out = a.summarize(f, r, cohorts=ids)
    assert out["primary"]["comparative_status"] == "unevaluable"
    assert out["absolute"]["both4"]["status"] == "unevaluable"
    assert out["forward_budget"]["on4"]["eligibility"] == {"withheld": 1, "eligible": 2}
    assert out["forward_budget"]["on4"]["missing"] == 1
    assert out["forward_budget"]["base"]["median"]["reference_share"] == pytest.approx(
        6.01 / 8.01
    )
    assert out["paired_rc"]["on4"]["available"] == 2
    assert out["paired_rc"]["both4"]["median_fractional_reduction"] == pytest.approx(
        4 / 8.01
    )
    assert out["paired_rc"]["ref4"]["median_absolute_reduction"] == pytest.approx(3)


@pytest.mark.parametrize(
    "bad",
    [
        "duplicate",
        "missing_arm",
        "negative",
        "nonfinite",
        "nonadditive",
        "missing_rc",
        "wrong_rc",
        "missing_row",
        "misbound",
    ],
)
def test_validation(bad):
    f, r, ids = fake(0, 0)
    arm = f[0]["arms"]["base"]
    if bad == "duplicate":
        f.append(deepcopy(f[0]))
    elif bad == "missing_arm":
        del f[0]["arms"]["ref4"]
    elif bad == "negative":
        arm["budget"]["on"] = -1
    elif bad == "nonfinite":
        arm["budget"]["on"] = float("nan")
    elif bad == "nonadditive":
        arm["budget"]["witness"] *= 0.2
    elif bad == "missing_rc":
        arm["budget"] = None
    elif bad == "wrong_rc":
        arm["pilot"]["rc"] = 1
    elif bad == "missing_row":
        r.pop()
    else:
        # Consistently swapped tokens in all states is still a misbinding.
        for row in r:
            if row["cohort"] == 0 and row["fixture"] in ("zero", "double"):
                row["token"] = a.baseline_acquire.token(
                    0, "double" if row["fixture"] == "zero" else "zero"
                )
    with pytest.raises(ValueError):
        a.summarize(f, r, cohorts=ids)
