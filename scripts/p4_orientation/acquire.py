"""Paired common-background rotations on the sharp F4 synthetic resolution slice."""

import numpy as np

from p4_precision_calibration import panel as precision
from p4_transfer_frontier import acquire as frontier

raw = precision.raw
k = precision.k
SIGMA = 60e-6
AMPLITUDE = 125e-6
FIXTURES = frontier.FIXTURES
STATES = ("nominal", "lab", *(f"r{j}" for j in range(8)))


def offset(state, theta):
    """Define the physical background shift, common to all four fixtures.

    The forward pair is an unoriented axis. Its quadratic constant has
    argument 2*theta, so swapping the two centers does not change the design.
    The conjugate fixture sees this same physical shift, not a mirrored shift.
    """
    if state not in STATES or not np.isfinite(theta):
        raise ValueError("registered state and finite pair angle required")
    if state == "nominal":
        return np.zeros(2)
    angle = np.pi / 7 if state == "lab" else 2 * theta + int(state[1:]) * np.pi / 4
    return AMPLITUDE * np.array([np.cos(angle), np.sin(angle)])


def cohort_rows(cohort):
    """Acquire the subject once, then change only the common offset on backgrounds."""
    if type(cohort) is not int or cohort < 0:
        raise ValueError("nonnegative integer cohort required")
    noises = {
        role: np.random.default_rng(
            np.random.SeedSequence([20261205, cohort, i])
        ).normal(size=(n, 128, 3))
        for i, (role, n) in enumerate(
            zip(precision.ROLES, (5, 5, 4, 25, 25), strict=True)
        )
    }
    geometry = {f: raw.parent.predecessor.geometry(cohort, f) for f in FIXTURES}
    theta = float(geometry["pair-d160"]["angle"])
    on = {
        f: precision.acquire(
            raw.parent.predecessor.observe(k.SUPPORT, geom, 0.10),
            noises["on"],
            SIGMA,
        )
        for f, geom in geometry.items()
    }
    rows = []
    for state in STATES:
        b = offset(state, theta)
        backgrounds = []
        for role, coords in (
            ("ref", raw.CROSS),
            ("witness", raw.CROSS),
            ("diagonal", raw.transfer.COORDS),
            ("off", precision.site.COORDS),
        ):
            probes = raw.parent.predecessor.prior.background_probes(coords + b)
            backgrounds.append(
                precision.acquire((probes, raw.measure(probes)), noises[role], SIGMA)
            )
        ref, budget, wf, external, site = precision.checks(backgrounds, "sharp", "F4")
        ext_ok, site_ok = external["supported"], site["supported"]
        for f, channel in on.items():
            # The inference uses observations and budgets only. Truth is scored
            # by the predecessor only after the external readout has been sealed.
            result, score = frontier._counterfactual(
                channel, geometry[f], ref, budget, wf, ext_ok
            )
            readout, scored = (result, score) if ext_ok and site_ok else ({}, {})
            rows.append(
                {
                    "cohort": cohort,
                    "state": state,
                    "fixture": f,
                    "theta": theta,
                    "bx": float(b[0]),
                    "by": float(b[1]),
                    "external_ok": ext_ok,
                    "site_ok": site_ok,
                    "external_status": result.get(
                        "status", "witness_transfer_mismatch"
                    ),
                    "status": readout.get(
                        "status",
                        "site_transfer_mismatch"
                        if ext_ok
                        else "witness_transfer_mismatch",
                    ),
                    "lower": readout.get("separation_lower"),
                    "upper": readout.get("separation_upper"),
                    "center_radius": readout.get("center_radius"),
                    "center_covered": scored.get("center_covered"),
                    "separation_covered": scored.get("separation_covered"),
                    "roles_covered": {
                        role: acq.error_ratio("sharp", "F4") <= 1.0
                        for role, acq in zip(
                            precision.ROLES,
                            (*backgrounds[:3], channel, backgrounds[3]),
                            strict=True,
                        )
                    },
                    "external_readout_seal": result.get("readout_seal_sha256"),
                    "readout_seal": readout.get("readout_seal_sha256"),
                    "external_seal": external["transfer_seal_sha256"],
                    "site_seal": site["site_seal_sha256"],
                    "budget_seal": budget["budget_seal_sha256"],
                    "background_hashes": [c.digest for c in backgrounds[:3]],
                    "off_hash": backgrounds[3].digest,
                    "on_hash": channel.digest,
                }
            )
    return rows
