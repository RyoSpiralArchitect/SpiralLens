"""Gaussian F2 and F4 radii for the fixed XY dense-moment adapter."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.stats import chi2

from p4_dense_moment_adapter_v0_1 import DenseMomentAdapter
from p4_raw_probe.bounds import NUMERICAL_MARGIN, _real


@lru_cache(maxsize=64)
def _quantiles(points, probes_per_point, delta):
    """Unit-sigma factors for the projected mean, linear term, and scatter."""
    mean_tail = delta / (2 * points)
    f4_tail = delta / (4 * points)
    if f4_tail == 0:
        raise ValueError("Gaussian tail probability underflow")
    p = probes_per_point
    return (
        np.sqrt(chi2.isf(mean_tail, 2)),
        np.sqrt(chi2.isf(f4_tail, 2)),
        np.sqrt(chi2.isf(f4_tail, 2 * (p - 1))) if p > 1 else 0.0,
    )


def moment_bounds(probes, *, sigma, delta):
    """Return N radii per field for observed (N,P,3) float64 probes.

    Condition on a fixed clean probe array and a fixed XY projection. At each
    position the P additive probe errors have independent isotropic Gaussian
    components with known standard deviation sigma. Positions can be dependent.

    Write z for the centered clean complex XY values and e for centered complex
    errors. Delta F4 = mean(z*e) + mean(e**2)/2. Since sum(z)=0 the linear
    term is unchanged if we use the uncentered errors. Its real and imaginary
    components are independent centered Gaussians, each with standard deviation
    sigma * RMS(z)/sqrt(P). Upper-bound RMS(z) by RMS(observed centered XY)+s,
    where s bounds RMS(e). The same s bounds the quadratic term by s**2/2.
    This uses the union bound on the clean-linear event and the scatter event;
    it requires no independence between the observed RMS and the linear term.

    For the simultaneous event at N positions, F2 uses tail delta/(2N), as in
    the raw-probe parent. The linear and scatter events each use delta/(4N).
    NUMERICAL_MARGIN is the engineering allowance for unit-scale float64.
    """
    DenseMomentAdapter._validate(probes)
    sigma = _real(sigma, "sigma")
    delta = _real(delta, "delta")
    if sigma.ndim or delta.ndim or not 0 < delta < 1:
        raise ValueError("sigma and delta must be scalars with 0 < delta < 1")
    n, p, _ = probes.shape
    q_mean, q_linear, q_scatter = _quantiles(n, p, float(delta))
    scale = float(sigma) / np.sqrt(p)
    with np.errstate(over="ignore", invalid="ignore"):
        f2 = np.full(n, scale * q_mean + NUMERICAL_MARGIN)
        f4 = np.zeros(n, dtype=np.float64)
        if p > 1:
            xy = probes[:, :, :2]
            observed = xy - xy.mean(axis=1, keepdims=True)
            observed_rms = np.sqrt(np.sum(observed**2, axis=2).mean(axis=1))
            s = scale * q_scatter
            f4 = scale * q_linear * (observed_rms + s) + 0.5 * s**2 + NUMERICAL_MARGIN
    if not np.isfinite(f2).all() or not np.isfinite(f4).all():
        raise ValueError("raw-to-moment propagation produced a nonfinite radius")
    return {"F2": f2, "F4": f4}
