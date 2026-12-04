"""Independent nominal pilots and paired evaluations on the registered sharp-F4 slice."""

from dataclasses import dataclass
import hashlib
from math import cos, pi, sin

import numpy as np

from p4_precision_calibration import panel as precision
from p4_transfer_frontier import acquire as frontier
from . import predict

raw = precision.raw
k = precision.k
FIXTURES = frontier.FIXTURES
STATES = ("nominal", "plus", "minus")
SIGMA = 60e-6
AMPLITUDE = 125e-6
NAMESPACE = 20261206
LAB_VECTOR = AMPLITUDE * complex(cos(pi / 7), sin(pi / 7))


def command(state):
    if state not in STATES:
        raise ValueError("registered command state required")
    return {"nominal": 0j, "plus": LAB_VECTOR, "minus": -LAB_VECTOR}[state]


def token(cohort, fixture):
    """Opaque join key, not a secret; never an argument to predict()."""
    if type(cohort) is not int or cohort < 0 or fixture not in FIXTURES:
        raise ValueError("nonnegative integer cohort and registered fixture required")
    return hashlib.sha256(
        f"spirallens.p4-blind-forecast.v1/{NAMESPACE}/{cohort}/{fixture}".encode(
            "ascii"
        )
    ).hexdigest()


def _noises(cohort, stage):
    if (
        type(cohort) is not int
        or cohort < 0
        or type(stage) is not int
        or stage not in (0, 1)
    ):
        raise ValueError("valid cohort and stage required")
    return {
        role: np.random.default_rng(
            np.random.SeedSequence([NAMESPACE, cohort, stage, idx])
        ).normal(size=(count, 128, 3))
        for idx, (role, count) in enumerate(
            zip(precision.ROLES, (5, 5, 4, 25, 25), strict=True)
        )
    }


@dataclass
class _PilotMeasurement:
    """Only measured moments and bounds; no clean comparator or error_ratio."""

    values: dict
    bounds: dict
    digest: str


def _measure_pilot(probes, noise):
    observed = probes + SIGMA * noise
    return _PilotMeasurement(
        raw.measure(observed),
        {
            "sharp": precision.sharp.moment_bounds(
                observed, sigma=SIGMA, delta=precision.DELTA
            )
        },
        k.HASH(observed),
    )


def _backgrounds(b, noises, *, pilot):
    disp = np.array([b.real, b.imag])
    channels = []
    for role, coords in (
        ("ref", raw.CROSS),
        ("witness", raw.CROSS),
        ("diagonal", raw.transfer.COORDS),
        ("off", precision.site.COORDS),
    ):
        probes = raw.parent.predecessor.prior.background_probes(coords + disp)
        channels.append(
            _measure_pilot(probes, noises[role])
            if pilot
            else precision.acquire((probes, raw.measure(probes)), noises[role], SIGMA)
        )
    return channels


def pilot_rows(cohort):
    """Generate nominal subjects; fit/forecast side receives no fixture truth or score."""
    noises = _noises(cohort, 0)
    bgs = _backgrounds(0j, noises, pilot=True)
    ref, budget, _, external, site = precision.checks(bgs, "sharp", "F4")
    admitted = external["supported"] and site["supported"]
    rows = []
    for f in FIXTURES:
        geometry = raw.parent.predecessor.geometry(cohort, f)
        probes, _ = raw.parent.predecessor.observe(k.SUPPORT, geometry, 0.10)
        channel = _measure_pilot(probes, noises["on"])
        result = (
            k.infer(channel.values["F4"], ref, budget, channel.bounds["sharp"]["F4"])
            if admitted
            else None
        )
        rows.append(
            {
                "token": token(cohort, f),
                "pilot": predict.extract_readout(result),
                "measurement_receipt": {
                    "external_ok": external["supported"],
                    "site_ok": site["supported"],
                    "background_hashes": [c.digest for c in bgs[:3]],
                    "on_hash": channel.digest,
                    "off_hash": bgs[3].digest,
                    "readout_seal": None
                    if result is None
                    else result["readout_seal_sha256"],
                    "external_seal": external["transfer_seal_sha256"],
                    "site_seal": site["site_seal_sha256"],
                    "budget_seal": budget["budget_seal_sha256"],
                },
            }
        )
    return sorted(rows, key=lambda row: row["token"])


def _zero_diagnostic(readout, status, coverage):
    """Positive disk margins include zero; negative margins exclude zero."""
    diag = {
        "reason": readout.get("reason", status),
        "roles_covered": coverage,
        "heldout_errors": readout.get("heldout_errors"),
        "heldout_limits": readout.get("heldout_limits"),
        "heldout_compatible": readout.get("heldout_compatible"),
        "heldout_margins": None,
        "curvature_margins": None,
        "coefficient_margins": None,
    }
    if not readout:
        return diag
    diag["heldout_margins"] = (
        np.asarray(readout["heldout_limits"]) - readout["heldout_errors"]
    ).tolist()
    diag["curvature_margins"] = {
        name: radius - float(np.linalg.norm(readout["curvature"][name]))
        for name, radius in readout["curvature_radii"].items()
    }
    if readout["coefficient_radii"] is not None:
        diag["coefficient_margins"] = (
            np.asarray(readout["coefficient_radii"])
            - np.linalg.norm(readout["polynomial_coefficients"], axis=1)
        ).tolist()
    return diag


def evaluation_rows(cohort):
    """Reveal truth for scoring only in the independent evaluation phase."""
    noises = _noises(cohort, 1)
    geometry = {f: raw.parent.predecessor.geometry(cohort, f) for f in FIXTURES}
    theta = float(geometry["pair-d160"]["angle"])
    on = {
        f: precision.acquire(
            raw.parent.predecessor.observe(k.SUPPORT, geom, 0.10), noises["on"], SIGMA
        )
        for f, geom in geometry.items()
    }
    rows = []
    for state in STATES:
        b = command(state)
        bgs = _backgrounds(b, noises, pilot=False)
        ref, budget, wf, external, site = precision.checks(bgs, "sharp", "F4")
        ext_ok, site_ok = external["supported"], site["supported"]
        for f, channel in on.items():
            result, score = frontier._counterfactual(
                channel, geometry[f], ref, budget, wf, ext_ok
            )
            readout, scored = (result, score) if ext_ok and site_ok else ({}, {})
            status = readout.get(
                "status",
                "site_transfer_mismatch" if ext_ok else "witness_transfer_mismatch",
            )
            coverage = {
                r: c.error_ratio("sharp", "F4") <= 1.0
                for r, c in zip(
                    precision.ROLES, (*bgs[:3], channel, bgs[3]), strict=True
                )
            }
            rows.append(
                {
                    "token": token(cohort, f),
                    "cohort": cohort,
                    "fixture": f,
                    "state": state,
                    "theta": theta,
                    "bx": b.real,
                    "by": b.imag,
                    "external_ok": ext_ok,
                    "site_ok": site_ok,
                    "external_status": result.get(
                        "status", "witness_transfer_mismatch"
                    ),
                    "status": status,
                    "lower": readout.get("separation_lower"),
                    "upper": readout.get("separation_upper"),
                    "center_radius": readout.get("center_radius"),
                    "center_covered": scored.get("center_covered"),
                    "separation_covered": scored.get("separation_covered"),
                    "roles_covered": coverage,
                    "zero_diagnostic": _zero_diagnostic(readout, status, coverage)
                    if f == "zero"
                    else None,
                    "background_hashes": [c.digest for c in bgs[:3]],
                    "on_hash": channel.digest,
                    "off_hash": bgs[3].digest,
                    "external_readout_seal": result.get("readout_seal_sha256"),
                    "readout_seal": readout.get("readout_seal_sha256"),
                    "external_seal": external["transfer_seal_sha256"],
                    "site_seal": site["site_seal_sha256"],
                    "budget_seal": budget["budget_seal_sha256"],
                }
            )
    return rows
