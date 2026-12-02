from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.stats import chi2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_dense_moment_adapter_v0_1 import DenseMomentAdapter  # noqa: E402
from p4_precision_calibration.sharp import moment_bounds  # noqa: E402
from p4_raw_probe import bounds as parent  # noqa: E402


@pytest.mark.parametrize("p", [2, 4, 128])
def test_clean_linear_radius_and_separate_gaussian_tails(p):
    # Centered RMS values are 5 and 10 at the two positions. Arbitrarily large
    # third components and planar translations vanish in the F4 calculation.
    probes = np.ones((2, p, 3)) * [0.5, 2, 120]
    probes[:, ::2, :] += np.array([[[6, 8, 1e7]], [[12, 16, 1e4]]])
    sigma, delta = 0.002, 0.04
    r = moment_bounds(probes, sigma=sigma, delta=delta)
    f2 = parent.moment_bounds(probes, sigma=sigma, delta=delta)["F2"]
    np.testing.assert_array_equal(r["F2"], f2)

    # A Rayleigh radius follows directly from two independent normal components.
    rayleigh = sigma * np.sqrt(-2 * np.log(delta / 8) / p)
    scatter = sigma * np.sqrt(chi2.isf(delta / 8, 2 * (p - 1)) / p)
    expected = rayleigh * (np.array([5.0, 10.0]) + scatter) + scatter**2 / 2
    np.testing.assert_allclose(
        r["F4"], expected + parent.NUMERICAL_MARGIN, rtol=1e-14, atol=0
    )
    old = parent.moment_bounds(probes, sigma=sigma, delta=delta)["F4"]
    if p == 2:
        assert np.all(r["F4"] > old)
    elif p == 128:
        assert np.all(r["F4"] < old)


def test_exact_covariance_of_clean_linear_term_uses_centered_complex_values():
    # Compute the linear map of each independent real axis to real/imag Delta
    # F4, including subtraction of the noise mean. For standard Gaussian input
    # its covariance is exactly the matrix product computed here.
    raw = np.array([2 + 4j, -1 + 1j, 1 - 2j, 4 + 1j, -3j])
    z = raw - raw.mean()
    p = len(raw)
    derivatives = []
    for phase in (1, 1j):
        for unit in np.eye(p):
            derivative = np.mean(z * (unit - unit.mean()) * phase)
            derivatives.append([derivative.real, derivative.imag])
    matrix = np.asarray(derivatives)
    np.testing.assert_allclose(
        matrix.T @ matrix, np.eye(2) * np.mean(abs(z) ** 2) / p, atol=1e-14
    )


def test_single_probe_and_zero_sigma():
    r = moment_bounds(np.ones((1, 1, 3)), sigma=1, delta=0.02)
    assert r["F4"].tolist() == [0.0]
    r = moment_bounds(np.ones((2, 8, 3)), sigma=0, delta=0.02)
    for values in r.values():
        np.testing.assert_array_equal(values, np.full(2, parent.NUMERICAL_MARGIN))


def test_registered_adapter_on_nonpanel_gaussian_development_draw():
    rng = np.random.default_rng(23)
    clean = rng.normal(size=(6, 128, 3))
    observed = clean + rng.normal(scale=1e-4, size=clean.shape)
    frame = np.broadcast_to(np.eye(3)[:, :2], (len(clean), 3, 2))
    adapter = DenseMomentAdapter()
    r = moment_bounds(observed, sigma=1e-4, delta=0.002)
    measured, baseline = adapter.moments(frame, observed), adapter.moments(frame, clean)
    for h in measured:
        assert np.all(np.linalg.norm(measured[h] - baseline[h], axis=1) <= r[h])


@pytest.mark.parametrize(
    "sigma,delta",
    [
        (-1, 0.5),
        (np.nan, 0.5),
        (1j, 0.1),
        (True, 0.1),
        ([1], 0.1),
        (1, 0),
        (1, 1),
        (1, np.inf),
        (1, [0.1]),
        (1, np.nextafter(0.0, 1.0)),
    ],
)
def test_invalid_gaussian_contract(sigma, delta):
    with pytest.raises(ValueError):
        moment_bounds(np.ones((1, 2, 3)), sigma=sigma, delta=delta)


@pytest.mark.parametrize(
    "probes",
    [
        np.ones((1, 2, 3), dtype=np.float32),
        np.ones((0, 2, 3)),
        np.ones((1, 0, 3)),
        np.ones((1, 4, 2)),
        np.full((1, 3, 3), np.inf),
        np.full((1, 2, 3), 1e308),
    ],
)
def test_invalid_or_overflowing_raw_probes(probes):
    with pytest.raises(ValueError):
        moment_bounds(probes, sigma=0.1, delta=0.01)
