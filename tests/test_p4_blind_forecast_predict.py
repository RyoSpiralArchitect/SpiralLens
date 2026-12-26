"""Anonymous pilot contract tests use literal readouts, no registered cohorts."""

import cmath
from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_blind_forecast import predict as p  # noqa: E402


def readout():
    return {
        "status": "one_not_excluded",
        "orientation": "antiholomorphic",
        "active_a": [0, 2],
        "discriminant": [1.5, 0],
        "curvature_radii": {"A": 20, "B": 0.1, "C": 1},
        "discriminant_radius": 0.05,
    }


def test_allowlist_strips_truth_and_opaque_identity_without_aliases():
    raw = readout()
    pilot = p.extract_readout(raw)
    assert set(pilot) == {
        "status",
        "orientation",
        "active_a",
        "active_a_radius",
        "discriminant",
        "discriminant_radius",
    }
    leak = dict(
        theta=0.35, fixture="secret", seed=999, id="x", roles_covered={}, outcome="two"
    )
    assert p.extract_readout({**raw, **leak}) == pilot
    for key, value in leak.items():
        with pytest.raises(ValueError, match="allowlist"):
            p.predict({**pilot, key: value}, 0.5j)
    raw["active_a"][1] = 6
    assert pilot["active_a"] == [0, 2]


def test_reverse_uses_fitted_product_and_selected_radius_even_if_one_is_not_excluded():
    raw = readout()
    reverse = p.extract_readout(raw)
    forward = p.extract_readout({**raw, "orientation": "holomorphic"})
    assert reverse["active_a_radius"] == 0.1 and forward["active_a_radius"] == 20
    minus = p.predict(reverse, -1j)
    assert minus["q"] == [0, 3]
    assert minus["r_q"] == pytest.approx(0.255)
    assert minus["r_s"] == pytest.approx(0.51)
    assert (minus["s"], minus["lo"], minus["hi"]) == pytest.approx((-5, -5.51, -4.49))
    assert minus["robust"] == minus["point"] == "loss"
    plus = p.predict(reverse, 1j)
    assert plus["robust"] == plus["point"] == "gain"
    assert plus["s"] == 7
    loose = p.predict(forward, -1j)
    assert loose["robust"] == "abstain" and loose["point"] == "loss"


def test_interval_covers_perturbed_products_in_both_disks():
    inp = p.extract_readout(readout())
    a, d = complex(*inp["active_a"]), complex(*inp["discriminant"])
    b = 0.13 + 0.07j
    pred = p.predict(inp, b)
    for x, y in product(range(7), repeat=2):
        aa = a + cmath.exp(1j * x) * inp["active_a_radius"]
        dd = d + cmath.exp(1j * y) * inp["discriminant_radius"]
        actual_delta = abs(aa * dd + b) ** 2 - abs(aa * dd) ** 2
        assert pred["lo"] <= actual_delta <= pred["hi"]


def test_interval_touches_zero_and_point_ties_are_abstentions():
    pilot = {
        **p.extract_readout(readout()),
        "active_a": [1, 0],
        "discriminant": [0, 0],
        "active_a_radius": 0,
        "discriminant_radius": 0.5,
    }
    boundary = p.predict(pilot, 1)
    assert boundary["lo"] == 0 and boundary["point"] == "gain"
    assert boundary["robust"] == "abstain"
    pilot.update(discriminant=[-0.5, 0], discriminant_radius=0)
    tie = p.predict(pilot, 1)
    assert tie["lo"] == tie["hi"] == 0
    assert tie["robust"] == tie["point"] == "abstain"
    pilot.update(discriminant=[0, 0])
    assert 0 < p.predict(pilot, 0.5e-10)["s"] < p.TIE
    assert p.predict(pilot, 0.5e-10)["robust"] == "abstain"


@pytest.mark.parametrize(
    "raw,reason",
    [
        (None, "withheld"),
        ({"status": "site_transfer_mismatch"}, "site_transfer_mismatch"),
        ({**readout(), "status": "out_of_family"}, "out_of_family"),
        ({**readout(), "status": "zero_not_excluded"}, "zero_not_excluded"),
        ({**readout(), "orientation": None}, "orientation-unavailable"),
        ({**readout(), "discriminant": None}, "coefficient-or-radius-unavailable"),
        (
            {**readout(), "curvature_radii": {"A": 5}},
            "coefficient-or-radius-unavailable",
        ),
    ],
)
def test_unavailable_is_not_a_point_call(raw, reason):
    pred = p.predict(p.extract_readout(raw), 1j)
    assert pred["point"] == pred["robust"] == "abstain" and pred["reason"] == reason
    assert all(pred[k] is None for k in ("q", "s", "r_q", "r_s", "lo", "hi"))


@pytest.mark.parametrize(
    "key,value",
    [
        ("active_a", [False, 1]),
        ("active_a", [0, float("inf")]),
        ("discriminant", [0, 1, 0]),
        ("discriminant_radius", -1),
    ],
)
def test_malformed_measured_values_fail_closed(key, value):
    with pytest.raises(ValueError):
        p.extract_readout({**readout(), key: value})
