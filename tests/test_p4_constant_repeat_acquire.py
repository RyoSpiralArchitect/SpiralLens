from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_constant_repeat import acquire as a  # noqa: E402
from p4_direction_projection import panel as prior  # noqa: E402


def test_exact_baseline_and_matched_design():
    rows = a.pilot_rows(9)
    assert rows == a.pilot_rows(9)
    assert len(rows) == 4
    for row, old in zip(rows, prior.pilot_rows(9), strict=True):
        assert row["token"] == old["token"]
        arms = row["arms"]
        b = arms["base"]
        assert b["pilot"] == old["pilot"]["projected"]
        receipt = b["receipt"]
        for k in (
            "external_ok",
            "site_ok",
            "budget_seal",
            "readout_seal",
            "external_seal",
            "site_seal",
        ):
            assert receipt["baseline"][k] == old["measurement_receipt"][k]
        assert receipt["used_sha256"]["on"] == old["measurement_receipt"]["on_hash"]
        for arm, item in arms.items():
            assert item["receipt"]["baseline"] == receipt["baseline"]
            for role, raws in item["receipt"]["raw_sha256"].items():
                repeated = (role == "on" and arm in ("on4", "both4")) or (
                    role in ("ref", "witness") and arm in ("ref4", "both4")
                )
                hashes = item["receipt"]["used_sha256"]
                assert len(raws) == len(set(raws)) == (4 if repeated else 1)
                assert raws[0] == receipt["used_sha256"][role]
                if repeated:
                    assert raws == arms["both4"]["receipt"]["raw_sha256"][role]
                    assert hashes[role] == arms["both4"]["receipt"]["used_sha256"][role]
                else:
                    assert hashes[role] == raws[0]
            B = item["budget"]
            assert B["rc"] == B["on"] + B["reference"]
            assert B["reference"] == B["disagreement"] + B["witness"] + B["numerical"]
            if item["eligibility"] == "eligible":
                assert item["pilot"]["rc"] == B["rc"]
                assert {
                    k: v for k, v in item["pilot"].items() if k not in ("c", "rc")
                } == {k: v for k, v in b["pilot"].items() if k not in ("c", "rc")}
        assert arms["on4"]["budget"]["on"] == arms["both4"]["budget"]["on"]
        assert (
            arms["ref4"]["budget"]["reference"] == arms["both4"]["budget"]["reference"]
        )
        assert arms["base"]["budget"]["on"] == arms["ref4"]["budget"]["on"]
        assert arms["base"]["budget"]["reference"] == arms["on4"]["budget"]["reference"]


def test_raw_pool_and_fixed_effective_sigma():
    co = 10
    first = a.parent._noises(co, 0)
    extra = a._extra_noises(co, first)
    for role, idx in (("ref", 0), ("witness", 1), ("on", 3)):
        assert len(extra[role]) == 3
        for k, n in enumerate(extra[role], 1):
            independent = np.random.default_rng(
                np.random.SeedSequence([20261207, co, 0, idx, k])
            ).normal(size=first[role].shape)
            np.testing.assert_array_equal(n, independent)
    clean = a.parent.raw.parent.predecessor.prior.background_probes(a.parent.raw.CROSS)
    inputs = [clean + a.parent.SIGMA * n for n in (first["ref"], *extra["ref"])]
    avg = sum(inputs) / 4
    (channel, hashes) = a._raw_channels(clean, first["ref"], extra["ref"])[4]
    assert hashes == [a.parent.k.HASH(x) for x in inputs]
    assert channel.digest == a.parent.k.HASH(avg)
    np.testing.assert_array_equal(channel.values["F4"], a.parent.raw.measure(avg)["F4"])
    assert not np.array_equal(
        channel.values["F4"], sum(a.parent.raw.measure(x)["F4"] for x in inputs) / 4
    )
    np.testing.assert_array_equal(
        channel.bounds["sharp"]["F4"],
        a.parent.precision.sharp.moment_bounds(
            avg, sigma=30e-6, delta=a.parent.precision.DELTA
        )["F4"],
    )


def test_no_gate_or_branch_rescue():
    good = {
        "status": "one_not_excluded",
        "orientation": "holomorphic",
        "polynomial_coefficients": [[2, 3]] * 6,
        "coefficient_radii": [2] * 6,
        "active_a": [2, 0],
        "active_L": [1, 0],
        "curvature_radii": {"A": 1, "B": 1},
        "inactive_linear_radius": 0.5,
    }
    withheld = a.bound.extract(None)
    assert a._constant_only(None, good) == (withheld, "baseline:withheld")
    assert a._constant_only(good, None) == (withheld, "donor:withheld")
    assert a._constant_only(good, {**good, "orientation": "antiholomorphic"}) == (
        withheld,
        "branch-mismatch",
    )
    zero = {"status": "zero_not_excluded"}
    assert a._constant_only(zero, good) == (withheld, "baseline:zero_not_excluded")
    assert a._constant_only(zero, zero, original=True)[0] == a.bound.extract(zero)
    donor = {
        **good,
        "status": "two_required_in_family",
        "active_L": [10, 10],
        "active_a": [10, 1],
        "polynomial_coefficients": [[3, 5]] * 6,
        "coefficient_radii": [1] * 6,
    }
    out, why = a._constant_only(good, donor)
    assert why == "eligible" and out == {**a.bound.extract(good), "c": [3, 5], "rc": 1}


def test_budget_does_not_silently_ignore_an_inconsistent_radius():
    assert a._decompose(None, {}) is None
    assert a._decompose({"coefficient_radii": None}, {}) is None
    with pytest.raises(ValueError, match="accounting"):
        a._decompose(
            {"coefficient_radii": [20], "coefficient_noise_radii": [3]},
            {
                "radii": [11],
                "row_disagreement": [1],
                "witness_radii": [8],
                "numerical_margin": 2,
            },
        )
