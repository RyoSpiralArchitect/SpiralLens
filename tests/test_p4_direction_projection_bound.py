"""Fixed literal coefficients only; no registered pilot/evaluation draws."""

import cmath
from itertools import product
import math
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_direction_projection import bound as p  # noqa: E402


def pair(z):
    return [complex(z).real, complex(z).imag]


def raw(a=1, linear=2, c=2j, ra=0.03, rl=0.10, rc=0.14):
    return {
        "status": "one_not_excluded",
        "orientation": "holomorphic",
        "active_a": pair(a),
        "active_L": pair(linear),
        "polynomial_coefficients": [pair(c)] + [[0, 0]] * 5,
        "curvature_radii": {"A": ra, "B": ra / 2, "C": 0.21},
        "inactive_linear_radius": rl,
        "coefficient_radii": [rc] + [1] * 5,
    }


def test_anonymous_measured_allowlist_branch_and_missingness():
    datum = raw()
    datum.update(theta=17, fixture="double", roles_covered={"on": True}, token="secret")
    pilot = p.extract(datum)
    assert set(pilot) == {
        "status",
        "orientation",
        "active_a",
        "active_L",
        "c",
        "ra",
        "rL",
        "rc",
    }
    assert (pilot["ra"], pilot["rL"], pilot["rc"]) == (0.03, 0.10, 0.14)
    for key in ("theta", "fixture", "roles_covered", "token"):
        with pytest.raises(ValueError, match="allowlist"):
            p.projected({**pilot, key: datum[key]}, 1)
    reverse = p.extract({**datum, "orientation": "antiholomorphic"})
    assert reverse["ra"] == 0.015
    for inp in (pilot, reverse):
        # No conjugation in output coordinates. Known b imaginary tests the sign.
        plus = p.projected(inp, 1j)
        assert plus["q"] == [1.0, -2.0]
        assert plus["s"] == -3 and p.projected(inp, -1j)["s"] == 5
        assert plus["robust"] == "loss"
    datum["polynomial_coefficients"][0][0] = 33
    assert pilot["c"] == [0, 2]


def test_directional_range_covers_joint_perturbations_of_three_disks():
    a, linear, c = 0.035 - 0.012j, -0.021 + 0.007j, -0.015 - 0.005j
    ra, rl, rc = 0.016, 0.014, 0.002
    inp = p.extract(raw(a, linear, c, ra, rl, rc))
    for b in (0.001 - 0.002j, -0.001 + 0.002j, 0.002 + 0.001j):
        observed = p.projected(inp, b)
        directions = [
            0,
            *(cmath.exp(1j * (2 * math.pi * k / 7 + 0.1)) for k in range(7)),
        ]
        for da, dl, dc in product(directions, repeat=3):
            actual = (linear + dl * rl) ** 2 / (4 * (a + da * ra)) - (c + dc * rc)
            change = abs(b) ** 2 + 2 * (b.conjugate() * actual).real
            assert observed["lo"] <= change <= observed["hi"]


def test_reciprocal_disk_center_is_shifted_and_exact_for_point_linear():
    a, linear, c, ra, rc = 1 + 2j, 0.5 - 0.7j, 0.02 + 0.03j, 0.8, 0.1
    b = complex(1, -2)
    u = b / abs(b)
    out = p.projected(p.extract(raw(a, linear, c, ra, 0, rc)), b)
    den = abs(a) ** 2 - ra**2
    center = (u.conjugate() * (linear**2 * a.conjugate() / (4 * den) - c)).real
    radius = abs(linear) ** 2 * ra / (4 * den) + rc + p.Q_NUM
    assert (out["projection_lo"], out["projection_hi"]) == pytest.approx(
        (center - radius, center + radius), abs=1e-15
    )
    assert out["grid_pad"] == 0
    assert out["s"] - out["lo"] != pytest.approx(out["hi"] - out["s"])


def test_lipschitz_padding_covers_extremum_between_nodes():
    # Support max of Re(exp(-2i phi)*z²/4) occurs at z=(1+rl) exp(i phi).
    # phi is exactly half way between grid angles, so taking the grid maximum
    # alone would not give an outer bound.
    phi, rl = math.pi / p.N_GRID, 0.8
    center = cmath.exp(1j * phi)
    u = cmath.exp(2j * phi)
    inp = p.extract(raw(1, center, 0, 0, rl, 0))
    out = p.projected(inp, u)
    exact = (1 + rl) ** 2 / 4
    assert out["grid_pad"] == pytest.approx(math.pi / p.N_GRID * rl * (1 + rl) / 2)
    assert out["projection_hi"] - out["grid_pad"] < exact <= out["projection_hi"]


def test_rotation_and_command_reversal_are_not_a_radial_envelope():
    inp = p.extract(raw(1, 1.2, 0, 0.08, 0.5, 0.01))
    a, minus, perpendicular = (p.projected(inp, b) for b in (1, -1, 1j))
    assert minus["projection_hi"] == pytest.approx(-a["projection_lo"])
    assert minus["projection_lo"] == pytest.approx(-a["projection_hi"])
    width1 = a["projection_hi"] - a["projection_lo"]
    width2 = perpendicular["projection_hi"] - perpendicular["projection_lo"]
    assert abs(width1 - width2) > 0.001


def test_point_and_endpoint_at_decision_boundary_abstain():
    inp = p.extract(raw(a=1, linear=0, c=0.5, ra=0, rl=0, rc=0))
    out = p.projected(inp, 1)
    assert out["point"] == out["robust"] == "abstain" and out["s"] == 0
    assert out["hi"] > 0 > out["lo"]
    # b tiny produces a positive point inside the *unchanged* tie margin.
    assert p.projected(p.extract(raw(1, 0, 0, 0, 0, 0)), 0.5e-10)["point"] == "abstain"


@pytest.mark.parametrize(
    "datum,reason",
    [
        (None, "withheld"),
        ({"status": "zero_not_excluded"}, "zero_not_excluded"),
        ({**raw(), "orientation": None}, "orientation-unavailable"),
        ({**raw(), "coefficient_radii": None}, "coefficient-or-radius-unavailable"),
        (raw(ra=1), "denominator-not-separated"),
    ],
)
def test_undefined_or_unadmitted_does_not_guess(datum, reason):
    out = p.projected(p.extract(datum), 1)
    assert out["point"] == out["robust"] == "abstain" and out["reason"] == reason
    assert all(out[k] is None for k in ("lo", "hi", "s", "q", "grid_pad"))


@pytest.mark.parametrize(
    "args",
    [
        {"active_L": [float("nan"), 0]},
        {"coefficient_radii": [-1, 1, 1, 1, 1, 1]},
        {"polynomial_coefficients": []},
        {"inactive_linear_radius": True},
    ],
)
def test_malformed_coefficients_fail_closed(args):
    with pytest.raises(ValueError):
        p.extract({**raw(), **args})
