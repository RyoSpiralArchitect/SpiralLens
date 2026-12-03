from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import p4_bounded_reference_v0_1 as witness  # noqa: E402
from p4_raw_probe import transfer  # noqa: E402


def affine(coords):
    return np.column_stack((np.ones(len(coords)), coords)) @ np.array(
        [[1.0, 0.25], [0.0, -0.5], [-0.5, 0.125]]
    )


def fit(h=1.0, offset=0.0):
    coords = witness.witness_stencil(h)
    return witness.fit_affine_witness(coords, affine(coords) + offset, np.full(5, 1e-7))


def test_transfer_disks_accept_independent_bounded_errors():
    coords = transfer.COORDS
    assert not set(map(tuple, coords)) & set(map(tuple, witness.witness_stencil(1.0)))
    assert coords.tolist() == [
        [-0.75, -0.75],
        [0.75, -0.75],
        [-0.75, 0.75],
        [0.75, 0.75],
    ]
    receipt = fit()
    observed = affine(coords)
    observed[:, 0] += np.array([1e-6, -1e-7, 0, 1e-7])
    check = transfer.check(receipt, observed, np.full(4, 1e-6))
    assert check["supported"] is True
    assert check["pointwise_supported"] == [True] * 4
    assert check["max_error"] == max(check["errors"])
    assert check["witness_fit_seal_sha256"] == receipt["witness_fit_seal_sha256"]
    seal = check.pop("transfer_seal_sha256")
    assert witness.SEAL(check) == seal


def test_one_transfer_position_can_reject_while_other_three_match():
    values = affine(transfer.COORDS)
    values[2, 0] += 0.01
    diagnostic = transfer.check(fit(), values, np.zeros(4))
    assert diagnostic["supported"] is False
    assert diagnostic["pointwise_supported"] == [True, True, False, True]


def test_coherent_blank_offset_only_visible_as_across_channel_discrepancy():
    values = affine(transfer.COORDS) + 0.02
    assert transfer.check(fit(), values, np.zeros(4))["supported"] is False
    assert transfer.check(fit(offset=0.02), values, np.zeros(4))["supported"] is True


def test_receipt_seal_and_registered_coordinates_are_required():
    receipt = fit()
    changed = deepcopy(receipt)
    changed["point_bounds"][0] *= 10
    for invalid in (None, {}, changed, fit(0.5)):
        with pytest.raises(ValueError):
            transfer.check(invalid, affine(transfer.COORDS), np.zeros(4))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("coords_sha256", "0" * 64),
        ("radii", [1000.0] * 3),
        ("fit_max_error", -1.0),
        ("fit_residual_used_as_error_bound", True),
        ("scientific_authority", 0),
        ("coefficient_sha256", "f" * 64),
        ("values_sha256", None),
    ],
)
def test_resealing_cannot_change_fit_contract(key, value):
    receipt = fit()
    del receipt["witness_fit_seal_sha256"]
    receipt[key] = value
    receipt["witness_fit_seal_sha256"] = witness.SEAL(receipt)
    with pytest.raises(ValueError):
        transfer.check(receipt, affine(transfer.COORDS), np.zeros(4))
