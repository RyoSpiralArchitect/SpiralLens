"""Compare a subject-off observation with the witness on the subject's ordered support."""

import numpy as np

import p4_bounded_reference_v0_1 as witness
from p4_raw_probe.transfer import _fit_parameters
from prototype_p4_bounded_observation_v0_1 import SUPPORT

COORDS = SUPPORT.copy()
COORDS.flags.writeable = False


def check(fit, measured, point_bounds):
    """Evaluate agreement at every subject location using separately acquired blanks.

    The caller supplies the subject-off moments and declared radii in COORDS
    order. An agreeing blank informs inference under a matched on/off
    background assumption. The test observes the off acquisition only.
    """
    coefficients, row_radii = _fit_parameters(fit)
    measured = witness._array(measured, COORDS.shape, "subject-off observations")
    bounds = witness._array(
        point_bounds, (len(COORDS),), "subject-off point bounds", nonnegative=True
    )
    design = np.column_stack((np.ones(len(COORDS)), COORDS))
    with np.errstate(over="ignore", invalid="ignore"):
        residual = measured - design @ coefficients
        errors = np.hypot(residual[:, 0], residual[:, 1])
        limits = np.abs(design) @ row_radii + bounds + witness.NUMERICAL_MARGIN
    if not (np.isfinite(errors).all() and np.isfinite(limits).all()):
        raise ValueError("nonfinite subject-off residual or budget")
    within = errors <= limits
    body = {
        "schema_version": "spirallens.p4-precision.subject-off.v0.1",
        "scope": "subject-off-observations-on-ordered-evaluation-support",
        "witness_fit_seal_sha256": fit["witness_fit_seal_sha256"],
        "coords_sha256": witness.HASH(COORDS),
        "measured_sha256": witness.HASH(measured),
        "point_bounds": bounds.tolist(),
        "errors": errors.tolist(),
        "limits": limits.tolist(),
        "max_error": float(errors.max()),
        "pointwise_supported": within.tolist(),
        "supported": bool(within.all()),
        "scientific_authority": False,
    }
    return {**body, "site_seal_sha256": witness.SEAL(body)}
