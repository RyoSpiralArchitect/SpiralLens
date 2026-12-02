from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import p4_bounded_reference_v0_1 as witness  # noqa: E402
from p4_precision_calibration import site  # noqa: E402
from prototype_p4_bounded_observation_v0_1 import SUPPORT  # noqa: E402


def affine(coords, offset=0.0):
    return np.column_stack((1 + coords[:, 0] / 2, coords[:, 1] / 4)) + offset


def fit(h=1.0, offset=0.0):
    coords = witness.witness_stencil(h)
    return witness.fit_affine_witness(
        coords, affine(coords, offset), np.full(len(coords), 2e-6)
    )


def test_checks_all_ordered_subject_positions_and_seals_the_measurement():
    assert site.COORDS.shape == (25, 2)
    np.testing.assert_array_equal(site.COORDS, SUPPORT)
    assert not site.COORDS.flags.writeable
    reported = affine(SUPPORT)
    declared = np.linspace(0, 1e-5, 25)
    reported[:, 0] += declared
    wf = fit()
    check = site.check(wf, reported, declared)
    assert check["supported"] is True
    assert check["pointwise_supported"] == [True] * 25
    assert check["coords_sha256"] == witness.HASH(SUPPORT)
    assert check["measured_sha256"] == witness.HASH(reported)
    assert check["witness_fit_seal_sha256"] == wf["witness_fit_seal_sha256"]
    design = np.column_stack((np.ones(25), SUPPORT))
    np.testing.assert_allclose(
        check["limits"],
        declared + np.abs(design) @ np.asarray(wf["radii"]) + witness.NUMERICAL_MARGIN,
        atol=1e-18,
        rtol=0,
    )
    seal = check.pop("site_seal_sha256")
    assert seal == witness.SEAL(check)


def test_single_subject_site_discrepancy_is_retained():
    reported = affine(SUPPORT)
    reported[17] += [0.001, -0.002]
    check = site.check(fit(), reported, np.zeros(25))
    assert check["supported"] is False
    assert np.flatnonzero(np.logical_not(check["pointwise_supported"])).tolist() == [17]
    assert check["max_error"] == check["errors"][17]


def test_common_shift_cancels_only_when_also_present_in_blank():
    shifted = fit(offset=[5e-4, -1e-4])
    zeros = np.zeros(25)
    assert site.check(shifted, affine(SUPPORT), zeros)["supported"] is False
    assert (
        site.check(shifted, affine(SUPPORT, [5e-4, -1e-4]), zeros)["supported"] is True
    )


@pytest.mark.parametrize(
    "values,bounds",
    [
        (np.zeros((4, 2)), np.zeros(4)),
        (np.zeros((25, 2)), 1e-4),
        (np.zeros((25, 2)), np.full(25, -1e-4)),
        (np.zeros((25, 2)), np.full(25, np.inf)),
        (np.ones((25, 2), dtype=bool), np.zeros(25)),
        (np.ones((25, 2), dtype=complex), np.zeros(25)),
        (np.full((25, 2), np.nan), np.zeros(25)),
    ],
)
def test_measured_inputs_require_finite_ordered_pointwise_values(values, bounds):
    with pytest.raises(ValueError):
        site.check(fit(), values, bounds)


def test_site_requires_registered_sealed_fit():
    changed = deepcopy(fit())
    changed["radii"][1] += 0.5
    for invalid in (None, {}, changed, fit(h=0.5)):
        with pytest.raises(ValueError):
            site.check(invalid, affine(SUPPORT), np.zeros(25))
