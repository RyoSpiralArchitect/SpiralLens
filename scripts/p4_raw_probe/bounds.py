"""Raw-probe error propagation for the NumPy adapter's fixed XY frame."""

from __future__ import annotations

import numpy as np
from scipy.stats import chi2

from p4_dense_moment_adapter_v0_1 import DenseMomentAdapter


NUMERICAL_MARGIN = 1e-12


def _real(value, label):
    """Keep booleans and complex inputs from passing as declared radii."""
    raw = np.asarray(value)
    if raw.dtype.kind not in "fiu" or (
        isinstance(value, (list, tuple))
        and any(
            isinstance(v, (bool, np.bool_))
            for v in np.asarray(value, dtype=object).flat
        )
    ):
        raise ValueError(f"{label} must be real numeric")
    result = np.asarray(raw, dtype=np.float64)
    if not np.isfinite(result).all() or np.any(result < 0):
        raise ValueError(f"{label} must be finite and nonnegative")
    return result


def moment_bounds(probes, *, rms_bound=None, sigma=None, delta=None):
    """Bound F2 and F4 error norms at each of N fixed measurement points.

    Supply observed float64 probes of shape (N, P, 3), in the adapter frame
    with columns e_x and e_y. Each deterministic radius bounds the RMS of
    the 3D perturbation over P probes at one point. For the Gaussian model,
    each coordinate error is iid N(0, sigma**2) across probes and coordinates.
    The simultaneous probability is at least 1-delta for this N-point batch
    under that model. Different point errors may be dependent.

    F2 is the projected mean. In complex XY coordinates F4 is one half of
    the mean of the squared centered probes. Writing y for centered observed
    probes and e for centered errors gives F4 error mean(y*e - e**2/2).
    Cauchy-Schwarz bounds its magnitude by RMS(y)*RMS(e) + RMS(e)**2/2.
    Centering and XY projection contract RMS. The additive numerical margin
    is an engineering allowance for the unit-scale float64 development panel.
    """
    DenseMomentAdapter._validate(probes)
    n, p, _ = probes.shape
    if rms_bound is not None:
        if sigma is not None or delta is not None:
            raise ValueError("choose exactly one raw-noise model")
        radii = _real(rms_bound, "rms_bound")
        if radii.shape not in ((), (n,)):
            raise ValueError("rms_bound must be scalar or have one entry per point")
        mean_radius = centered_rms_radius = np.broadcast_to(radii, (n,))
    else:
        if sigma is None or delta is None:
            raise ValueError("supply rms_bound or both sigma and delta")
        sigma = _real(sigma, "sigma")
        delta = _real(delta, "delta")
        if sigma.ndim or delta.ndim or not 0 < delta < 1:
            raise ValueError("sigma and delta must be scalars with 0 < delta < 1")
        tail = float(delta) / (2 * n)
        if tail == 0:
            raise ValueError("Gaussian tail probability underflow")
        # The Gaussian sample mean has 2 planar degrees of freedom. Centered
        # XY scatter has 2(P-1). The union bound covers both at all N points.
        scale = float(sigma) / np.sqrt(p)
        mean_radius = np.full(n, scale * np.sqrt(chi2.isf(tail, 2)))
        centered_rms_radius = (
            scale * np.sqrt(chi2.isf(tail, 2 * (p - 1))) if p > 1 else 0.0
        )

    # A single observation has identically zero centered covariance.
    with np.errstate(over="ignore", invalid="ignore"):
        f2 = mean_radius + NUMERICAL_MARGIN
        f4 = np.zeros(n, dtype=np.float64)
        if p > 1:
            xy = probes[:, :, :2]
            centered = xy - xy.mean(axis=1, keepdims=True)
            observed_rms = np.sqrt(np.sum(centered**2, axis=2).mean(axis=1))
            s = centered_rms_radius
            f4 = s * observed_rms + 0.5 * s**2 + NUMERICAL_MARGIN
    if not np.isfinite(f2).all() or not np.isfinite(f4).all():
        raise ValueError("raw-to-moment propagation produced a nonfinite radius")
    return {"F2": f2, "F4": f4}
