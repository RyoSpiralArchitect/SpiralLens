"""Check the fitted background against four separately observed diagonal blanks."""

from __future__ import annotations

import re

import numpy as np

import p4_bounded_reference_v0_1 as witness

COORDS = np.array([(x, y) for y in (-0.75, 0.75) for x in (-0.75, 0.75)])
COORDS.flags.writeable = False


def _fit_parameters(fit):
    """Check the receipt's seal, ordered fit design, assumptions and error rule."""
    if type(fit) is not dict:
        raise ValueError("a sealed affine witness fit is required")
    seal = "witness_fit_seal_sha256"
    body = {key: value for key, value in fit.items() if key != seal}
    if fit.get(seal) != witness.SEAL(body):
        raise ValueError("affine witness fit seal mismatch")
    coords = witness.witness_stencil(1.0)
    if (
        body.get("schema_version") != witness.WITNESS_SCHEMA
        or body.get("scope") != "synthetic-conditional"
        or type(body.get("placement_radius")) is not float
        or body["placement_radius"] != 1.0
        or body.get("coords_sha256") != witness.HASH(coords)
        or type(body.get("values_sha256")) is not str
        or not re.fullmatch("[0-9a-f]{64}", body["values_sha256"])
        or body.get("numerical_margin") != witness.NUMERICAL_MARGIN
        or body.get("budget_rule") != "abs(pinv([1,x,y]))@point_bounds+numerical_margin"
        or any(
            body.get(key) is not False
            for key in (
                "scientific_authority",
                "empirical_confidence",
                "calibrated_confidence",
                "physical_independence_verified",
                "fit_residual_used_as_error_bound",
            )
        )
        or any(
            body.get(key) is not True
            for key in (
                "affine_channel_is_declared_assumption",
                "point_error_bounds_are_declared_assumptions",
            )
        )
    ):
        raise ValueError("invalid witness fit design or scope")
    witness._array(body.get("fit_max_error"), (), "fit residual", nonnegative=True)
    coefficients = witness._array(body.get("coefficients"), (3, 2), "coefficients")
    fit_bounds = witness._array(
        body.get("point_bounds"), (5,), "fit point bounds", nonnegative=True
    )
    radii = witness._array(body.get("radii"), (3,), "fit row radii", nonnegative=True)
    design = np.column_stack((np.ones(5), coords))
    expected_radii = (
        np.abs(np.linalg.pinv(design)) @ fit_bounds + witness.NUMERICAL_MARGIN
    )
    if body.get("coefficient_sha256") != witness.HASH(
        coefficients
    ) or not np.array_equal(expected_radii, radii):
        raise ValueError("witness fit coefficient hash or propagated radii mismatch")
    return coefficients, radii


def check(witness_fit, measured, point_bounds):
    """Test all four observations against the registered affine prediction disks."""
    coefficients, radii = _fit_parameters(witness_fit)
    values = witness._array(measured, (4, 2), "transfer blank observations")
    bounds = witness._array(
        point_bounds, (4,), "transfer point bounds", nonnegative=True
    )
    design = np.column_stack((np.ones(4), COORDS))
    with np.errstate(over="ignore", invalid="ignore"):
        residual = values - design @ coefficients
        errors = np.hypot(residual[:, 0], residual[:, 1])
        limits = np.abs(design) @ radii + bounds + witness.NUMERICAL_MARGIN
    if not (np.isfinite(errors).all() and np.isfinite(limits).all()):
        raise ValueError("nonfinite transfer residual or budget")
    within = errors <= limits
    body = {
        "schema_version": "spirallens.p4-raw-probe.blank-transfer.v0.1",
        "witness_fit_seal_sha256": witness_fit["witness_fit_seal_sha256"],
        "coords_sha256": witness.HASH(COORDS),
        "measured_sha256": witness.HASH(values),
        "point_bounds": bounds.tolist(),
        "errors": errors.tolist(),
        "limits": limits.tolist(),
        "max_error": float(errors.max()),
        "pointwise_supported": within.tolist(),
        "supported": bool(within.all()),
        "scope": "four-observed-background-positions",
        "scientific_authority": False,
    }
    return {**body, "transfer_seal_sha256": witness.SEAL(body)}
