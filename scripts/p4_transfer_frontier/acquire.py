"""Paired sharp-F4 acquisitions along a fixed-direction on/off background mismatch."""

import numpy as np

from p4_precision_calibration import panel as precision

raw = precision.raw
k = precision.k
SIGMAS = tuple(t / 1_000_000 for t in range(40, 81, 5))
AMP = (0, 1, 2, 4, 8, 16, 32)
STATES = tuple((a, f) for a in AMP for f in (range(5) if a else (0,)))
FIXTURES = ("double", "pair-d160", "reverse-d160", "zero")


def _clean_background(coords, ticks):
    # Integer product units keep identical physical offsets identical in the cache.
    probes = raw.parent.predecessor.prior.background_probes(
        coords + (ticks / 128) * raw.OFFSET
    )
    return probes, raw.measure(probes)


def _counterfactual(channel, truth, ref, budget, wf, eligible):
    """Seal external-only inference before scoring with synthetic truth."""
    if not eligible:
        return {}, {}
    result = k.infer(channel.values["F4"], ref, budget, channel.bounds["sharp"]["F4"])
    score = raw.parent.score(
        result,
        truth,
        ref,
        np.asarray(wf["coefficients"]),
        np.asarray(wf["radii"]),
        witness_consumed=True,
    )
    return result, score


def cohort_rows(cohort):
    """Each row compares two gates on the same four calibration/subject channels and blank."""
    noises = {
        role: np.random.default_rng(
            np.random.SeedSequence([20261204, cohort, i])
        ).normal(size=(n, 128, 3))
        for i, (role, n) in enumerate(
            zip(precision.ROLES, (5, 5, 4, 25, 25), strict=True)
        )
    }
    cross = {a: _clean_background(raw.CROSS, 4 * a) for a in AMP}
    diag = {a: _clean_background(raw.transfer.COORDS, 4 * a) for a in AMP}
    off = {
        t: _clean_background(precision.site.COORDS, t)
        for t in sorted({a * f for a, f in STATES})
    }
    geometry = {f: raw.parent.predecessor.geometry(cohort, f) for f in FIXTURES}
    clean_on = {
        f: raw.parent.predecessor.observe(k.SUPPORT, geom, 0.10)
        for f, geom in geometry.items()
    }
    rows = []
    for sigma in SIGMAS:
        blanks = {t: precision.acquire(c, noises["off"], sigma) for t, c in off.items()}
        on = {f: precision.acquire(c, noises["on"], sigma) for f, c in clean_on.items()}
        for a in AMP:
            bgs = [
                precision.acquire(c, noises[r], sigma)
                for c, r in zip(
                    (cross[a], cross[a], diag[a]), precision.ROLES[:3], strict=True
                )
            ]
            ref, budget, wf, external, nominal_off = precision.checks(
                (*bgs, blanks[0]), "sharp", "F4"
            )
            ext_ok = external["supported"]
            inferred = {
                f: _counterfactual(channel, geometry[f], ref, budget, wf, ext_ok)
                for f, channel in on.items()
            }
            for follow in range(5) if a else (0,):
                blank = blanks[a * follow]
                onsite = (
                    precision.site.check(
                        wf, blank.values["F4"], blank.bounds["sharp"]["F4"]
                    )
                    if a * follow
                    else nominal_off
                )
                allowed = ext_ok and onsite["supported"]
                for f, channel in on.items():
                    result, score = inferred[f]
                    readout, scored = (result, score) if allowed else ({}, {})
                    rows.append(
                        {
                            "cohort": cohort,
                            "sigma": sigma,
                            "amp": a,
                            "follow": follow,
                            "fixture": f,
                            "external_ok": ext_ok,
                            "site_ok": onsite["supported"],
                            "external_status": result.get(
                                "status", "witness_transfer_mismatch"
                            ),
                            "status": readout.get(
                                "status",
                                "site_transfer_mismatch"
                                if ext_ok
                                else "witness_transfer_mismatch",
                            ),
                            "external_readout_seal": result.get("readout_seal_sha256"),
                            "readout_seal": readout.get("readout_seal_sha256"),
                            "lower": readout.get("separation_lower"),
                            "upper": readout.get("separation_upper"),
                            "center_radius": readout.get("center_radius"),
                            "center_covered": scored.get("center_covered"),
                            "separation_covered": scored.get("separation_covered"),
                            "roles_covered": {
                                r: c.error_ratio("sharp", "F4") <= 1.0
                                for r, c in zip(
                                    precision.ROLES, (*bgs, channel, blank), strict=True
                                )
                            },
                            "budget_seal": budget["budget_seal_sha256"],
                            "external_seal": external["transfer_seal_sha256"],
                            "site_seal": onsite["site_seal_sha256"],
                            "background_hashes": [c.digest for c in bgs],
                            "on_hash": channel.digest,
                            "off_hash": blank.digest,
                        }
                    )
    return rows
