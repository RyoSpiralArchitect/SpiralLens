from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_dense_moment_adapter_v0_1 import DenseMomentAdapter  # noqa: E402
from p4_raw_probe.bounds import NUMERICAL_MARGIN, moment_bounds  # noqa: E402


def measured(clean, observed):
    frame = np.broadcast_to(np.eye(3)[:, :2], (len(clean), 3, 2))
    adapter = DenseMomentAdapter()
    first, second = adapter.moments(frame, clean), adapter.moments(frame, observed)
    return {h: np.linalg.norm(second[h] - first[h], axis=1) for h in first}


def test_common_shift_reaches_projected_mean_bound_and_preserves_spin_two():
    rng = np.random.default_rng(497)
    clean = rng.normal(size=(3, 11, 3))
    b = np.array([0.0, 0.25, 0.4])
    observed = clean.copy()
    observed[:, :, 0] += b[:, None]
    bounds = moment_bounds(observed, rms_bound=b)
    error = measured(clean, observed)
    np.testing.assert_allclose(error["F2"], bounds["F2"] - NUMERICAL_MARGIN, atol=1e-15)
    np.testing.assert_allclose(error["F4"], 0, atol=1e-15)


def test_collinear_opposed_centered_error_attains_f4_bound():
    # y alternates ±1, and the clean field alternates ±(1+b), along a
    # rotated XY line. Thus the cross term and quadratic term align.
    axis = np.array([3 / 5, 4 / 5, 0.0])
    observed = (np.array([-1, 1, -1, 1])[:, None] * axis)[None]
    b = 0.125
    clean = observed * (1 + b)
    bounds = moment_bounds(observed, rms_bound=b)
    error = measured(clean, observed)
    np.testing.assert_allclose(error["F2"], 0, atol=1e-15)
    np.testing.assert_allclose(error["F4"], bounds["F4"] - NUMERICAL_MARGIN, atol=1e-15)


def test_deterministic_bound_permits_sparsely_concentrated_raw_error():
    rng = np.random.default_rng(8123)
    clean = rng.normal(size=(2, 17, 3))
    observed = clean.copy()
    b = 0.03
    observed[:, 0, :] += b * np.sqrt(17) * np.array([0.48, 0.64, 0.6])
    bounds = moment_bounds(observed, rms_bound=b)
    assert all(
        np.all(error <= bounds[h]) for h, error in measured(clean, observed).items()
    )


def test_gaussian_formula_uses_mean_and_centered_scatter_degrees_of_freedom():
    observed = np.zeros((3, 4, 3))
    observed[:, :, 0] = [-1, 1, -1, 1]
    sigma, delta = 0.02, 0.05
    bounds = moment_bounds(observed, sigma=sigma, delta=delta)
    tail = delta / 6
    f2 = sigma / 2 * np.sqrt(-2 * np.log(tail))
    s = sigma / 2 * np.sqrt(chi2.isf(tail, 6))
    np.testing.assert_allclose(bounds["F2"], f2 + NUMERICAL_MARGIN)
    np.testing.assert_allclose(bounds["F4"], s + s * s / 2 + NUMERICAL_MARGIN)
    tighter_tail = moment_bounds(observed, sigma=sigma, delta=delta / 100)
    assert all(np.all(tighter_tail[h] > bounds[h]) for h in bounds)


@pytest.mark.parametrize("kwargs", [{"rms_bound": 0.3}, {"sigma": 0.2, "delta": 0.01}])
def test_single_probe_has_zero_f4_error(kwargs):
    bounds = moment_bounds(np.ones((2, 1, 3)), **kwargs)
    np.testing.assert_array_equal(bounds["F4"], np.zeros(2))
    assert np.all(bounds["F2"] > 0)


def test_zero_sigma_has_only_float_allowance():
    obs = np.ones((2, 128, 3))
    bounds = moment_bounds(obs, sigma=0, delta=0.02)
    for h in ("F2", "F4"):
        np.testing.assert_array_equal(bounds[h], np.full(2, NUMERICAL_MARGIN))


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"rms_bound": 0, "sigma": 0},
        {"sigma": 0},
        {"delta": 0.01},
        {"sigma": -1, "delta": 0.05},
        {"sigma": 1, "delta": 0},
        {"sigma": 1, "delta": 1},
        {"sigma": 1, "delta": np.nextafter(0.0, 1.0)},
        {"sigma": [1], "delta": 0.01},
        {"rms_bound": [0.1, False]},
        {"rms_bound": np.nan},
        {"rms_bound": [-0.2, 0]},
        {"rms_bound": [0.1]},
        {"rms_bound": 1j},
        {"rms_bound": "0.1"},
    ],
)
def test_unsupported_or_ambiguous_noise_contract_is_rejected(kwargs):
    with pytest.raises(ValueError):
        moment_bounds(np.ones((2, 4, 3)), **kwargs)


@pytest.mark.parametrize(
    "observed",
    [
        np.ones((1, 0, 3)),
        np.ones((0, 2, 3)),
        np.ones((2, 3)),
        np.ones((1, 3, 2)),
        np.ones((1, 2, 3), dtype=np.float32),
        np.full((1, 2, 3), np.inf),
        np.full((1, 2, 3), 1e308),
    ],
)
def test_invalid_or_overflowing_observation_is_rejected(observed):
    with pytest.raises(ValueError):
        moment_bounds(observed, rms_bound=1)
