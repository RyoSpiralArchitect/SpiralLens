"""Independent nominal blank and both4 pilots. No evaluation or truth scoring."""

from math import isfinite

import numpy as np

from p4_blind_forecast import acquire as parent
from p4_constant_repeat import acquire as repeat
from p4_direction_projection import bound
from p4_transfer_frontier import analysis as reader

ZERO_NAMESPACE = 20261217
ZERO_STAGE = 2
SIDES = ("plus", "minus")
ZERO_LABELS = ("survive", "warn", "unavailable")
UNAVAILABLE = ("withheld", "common_mode_unidentified")


def zero_forecast(measured, b):
    """Transport only the nominal fitted constant, not the evaluation data."""
    if type(measured) is not dict or set(measured) != {"status", "c", "rc"}:
        raise ValueError("zero pilot allowlist required")
    status = measured["status"]
    if status not in reader.OUTCOMES | {"withheld"}:
        raise ValueError("unknown zero readout")
    if type(b) is not complex or not isfinite(abs(b)) or not abs(b):
        raise ValueError("expected finite nonzero complex displacement")
    c = bound.prior._pair(measured["c"])
    rc = bound.prior._radius(measured["rc"])
    if status in UNAVAILABLE:
        if c is not None or rc is not None:
            raise ValueError("unavailable pilot carries a constant")
        return {"label": "unavailable", "margin": None}
    if c is None or rc is None:
        raise ValueError("missing constant or radius on admitted zero pilot")
    nominal = complex(*c)
    if status == reader.ZERO and abs(nominal) > rc:
        raise ValueError("nominal zero contradicts its constant disk")
    margin = rc - abs(nominal - b)
    if not isfinite(margin):
        raise ValueError("nonfinite transported margin")
    return {
        "label": "survive" if status == reader.ZERO and margin >= 0 else "warn",
        "margin": margin or 0.0,
    }


def screen(sign, zero_label):
    if sign not in ("gain", "loss", "abstain") or zero_label not in ZERO_LABELS:
        raise ValueError("invalid signed call or zero forecast")
    return sign if zero_label == "survive" else "abstain"


def _zero_noises(cohort):
    return {
        role: np.random.default_rng(
            np.random.SeedSequence([ZERO_NAMESPACE, cohort, ZERO_STAGE, idx])
        ).normal(size=(n, 128, 3))
        for idx, (role, n) in enumerate(
            zip(parent.precision.ROLES, (5, 5, 4, 25, 25), strict=True)
        )
    }


def zero_pilot(cohort):
    """One single-read nominal blank; all five streams separate from the pair."""
    noise = _zero_noises(cohort)
    backgrounds = parent._backgrounds(0j, noise, pilot=True)
    checks = parent.precision.checks(backgrounds, "sharp", "F4")
    # No subject geometry is needed: for zero, observe uses exactly these probes.
    probes = parent.raw.parent.predecessor.prior.background_probes(parent.k.SUPPORT)
    channel = parent._measure_pilot(probes, noise["on"])
    result = repeat._inference(channel, checks)
    receipt = repeat._receipt(result, checks)
    receipt["observed_sha256"] = {
        role: acq.digest
        for role, acq in zip(
            parent.precision.ROLES,
            (*backgrounds[:3], channel, backgrounds[3]),
            strict=True,
        )
    }
    measured = {"status": receipt["status"], "c": None, "rc": None}
    if result is not None and result["coefficient_radii"] is not None:
        measured.update(
            c=result["polynomial_coefficients"][0], rc=result["coefficient_radii"][0]
        )
    return {
        "measured": measured,
        "receipt": receipt,
        **{s: zero_forecast(measured, parent.command(s)) for s in SIDES},
    }


def cohort_pilot(cohort):
    # Only the separate zero pilot controls withholding. No fixture identities
    # or joint decisions enter either numerical forecast.
    control = zero_pilot(cohort)
    subjects = []
    for record in repeat.pilot_rows(cohort):
        data = record["arms"]["both4"]
        calls = {}
        for side in SIDES:
            base = bound.projected(data["pilot"], parent.command(side))
            calls[side] = {
                "base": base,
                "screened": screen(base["robust"], control[side]["label"]),
            }
        subjects.append({"token": record["token"], **data, **calls})
    # Public opaque join key outside the numerical functions; no secrecy claim.
    return {
        "key": parent.token(cohort, "zero"),
        "control": control,
        "subjects": subjects,
    }
