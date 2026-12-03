"""Development fixtures for paired direction forecasts (no campaign draws)."""

from itertools import product
from math import cos, pi, sin
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_orientation import analysis as a  # noqa: E402


def rows():
    data = []
    for c, s, f in product(range(4), a.STATES, a.FIXTURES):
        theta = (pi / 14, pi / 14 + pi / 2, 0, pi / 3)[c]
        phase = 2 * theta + int(s[1:]) * pi / 4 if s.startswith("r") else pi / 7
        amp = 0 if s == "nominal" else 125e-6
        two = c in ({1, 2} if s in ("nominal", "r4") else {0, 2})
        ext = (
            a.parent.ZERO
            if f == "zero"
            else a.parent.ONE
            if f == "double" or not two
            else a.parent.TWO
        )
        has = f != "zero"
        data.append(
            dict(
                cohort=c,
                state=s,
                fixture=f,
                theta=theta,
                bx=amp * cos(phase),
                by=amp * sin(phase),
                external_ok=True,
                site_ok=True,
                external_status=ext,
                status=ext,
                lower=(0.02 if ext == a.parent.TWO else 0) if has else None,
                upper=0.20 if has else None,
                center_radius=0.02 if has else None,
                center_covered=True if has else None,
                separation_covered=True if has else None,
                roles_covered={k: not (c == 1 and k == "on") for k in a.parent.ROLES},
            )
        )
    return data


def test_registered_transitions_and_conditioning():
    rr = rows()
    result = a.summarize(iter(rr), cohorts=range(4))
    assert result == a.summarize(reversed(rr), cohorts=[2, 0, 3, 1])
    assert result["row_count"] == 160 and result["cohort_count"] == 4
    assert result["role_miss_cohorts"]["on"] == [1]
    assert not any(result["role_miss_cohorts"][k] for k in a.parent.ROLES if k != "on")
    assert [r["state"] for r in result["cells"]] == list(a.STATES)
    base, lab = result["cells"][:2]
    assert base["forecast"]["joint_forward"]["by_sign"]["abstain"] == dict(
        gain=0, loss=0, both=2, neither=2
    )
    eq = dict(gain=1, loss=1, both=1, neither=1)
    assert result["direct_forward_r4_to_r0"] == eq
    for m in a.READOUTS:
        assert lab["transitions"][m] == eq
    pred = lab["forecast"]["joint_forward"]
    assert pred["switchers"] == pred["called_switchers"] == 2
    assert pred["correct_gains"] == pred["correct_losses"] == 1
    assert sum(sum(k.values()) for k in pred["by_sign"].values()) == 4
    assert lab["joint_forward"] == lab["joint_reverse"] == 2
    assert lab["fixtures"]["zero"]["statuses"] == {a.parent.ZERO: 4}


def test_forecast_reversal_tie_and_antipodes():
    assert a.forecast(pi / 4, 0, 125e-6, reverse=False) == "gain"
    assert a.forecast(pi / 4, 0, 125e-6, reverse=True) == "loss"
    assert a.forecast(0, -125e-6, 0, reverse=False) == "loss"
    assert a.forecast(0, -2 * a.Q, 0, reverse=False) == "abstain"
    assert a.forecast(0.1, 0, 0, reverse=True) == "abstain"


def test_controls_and_coverage_can_remove_apparent_gains_independently():
    rr = rows()
    for r in rr:
        if r["state"] == "lab" and r["cohort"] == 0 and r["fixture"] == "zero":
            r["external_status"] = r["status"] = "curvature_unresolved"
        if r["state"] == "lab" and r["cohort"] == 2 and r["fixture"] == "reverse-d160":
            r["center_covered"] = False
    lab = a.summarize(rr, cohorts=range(4))["cells"][1]
    assert (
        lab["forward_two"],
        lab["joint_forward"],
        lab["reverse_two"],
        lab["joint_reverse"],
    ) == (2, 1, 2, 0)
    assert lab["transitions"]["joint_forward"]["gain"] == 0
    assert lab["transitions"]["forward_two"]["gain"] == 1
    assert lab["fixtures"]["reverse-d160"]["center_misses"] == 1


def test_veto_counts_as_unavailable_and_preserves_external_status_and_misses():
    rr = rows()
    for r in rr:
        if r["state"] == "r4":
            r.update(
                site_ok=False,
                status=a.parent.SITE_VETO,
                lower=None,
                upper=None,
                center_radius=None,
                center_covered=None,
                separation_covered=None,
            )
    cell = a.summarize(rr, cohorts=range(4))["cells"][6]
    assert cell["state"] == "r4"
    assert (cell["admitted"], cell["withheld"], cell["all_fixtures_roles_covered"]) == (
        0,
        4,
        3,
    )
    assert cell["fixtures"]["pair-d160"]["external_statuses"][a.parent.TWO] == 2
    assert cell["joint_forward"] == cell["forward_two"] == 0


@pytest.mark.parametrize(
    "issue",
    [
        "duplicate",
        "missing",
        "key",
        "state",
        "fixture",
        "theta",
        "cohort-angle",
        "vector",
        "amplitude",
        "direction",
        "veto",
        "radius",
        "scored",
        "coverage",
        "roles",
        "gates",
    ],
)
def test_invalid_input_fails_closed(issue):
    rr = rows()
    r = rr[0]
    if issue == "duplicate":
        rr.append(r)
    elif issue == "missing":
        rr.pop()
    elif issue == "key":
        r["cohort"] = True
    elif issue == "state":
        r["state"] = "r8"
    elif issue == "fixture":
        r["fixture"] = "anything"
    elif issue == "theta":
        r["theta"] = float("nan")
    elif issue == "cohort-angle":
        r["theta"] += 0.2
    elif issue == "vector":
        rr[4]["bx"] += 1e-16
    elif issue == "amplitude":
        for v in rr:
            if v["state"] == "r0":
                v["bx"] *= 2
    elif issue == "direction":
        for v in rr:
            if v["state"] == "r1":
                v["bx"], v["by"] = -v["by"], v["bx"]
    elif issue == "veto":
        r["site_ok"] = False
    elif issue == "radius":
        r["center_radius"] = -0.1
    elif issue == "scored":
        rr[3]["center_radius"] = 0.1
    elif issue == "coverage":
        r["separation_covered"] = False
    elif issue == "roles":
        r["roles_covered"].pop("on")
    elif issue == "gates":
        r.update(
            site_ok=False,
            status=a.parent.SITE_VETO,
            lower=None,
            upper=None,
            center_radius=None,
            center_covered=None,
            separation_covered=None,
        )
    with pytest.raises(ValueError):
        a.summarize(rr, cohorts=range(4))


@pytest.mark.parametrize("ids", [[], [1, 1], [False], [-1], ["9"]])
def test_invalid_registered_ids(ids):
    with pytest.raises(ValueError):
        a.summarize([], cohorts=ids)
