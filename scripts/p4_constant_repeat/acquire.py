"""Matched nominal raw repeats, changing only the fitted constant and its disk."""

from math import isclose

import numpy as np

from p4_blind_forecast import acquire as parent
from p4_direction_projection import bound

ARMS = ("base", "on4", "ref4", "both4")
REPEATED = ("ref", "witness", "on")
REPEAT_NAMESPACE = 20261207


def _extra_noises(cohort, first):
    """Three fresh observed-noise draws per selected role; same inputs across arms."""
    return {
        role: tuple(
            np.random.default_rng(
                np.random.SeedSequence(
                    [
                        REPEAT_NAMESPACE,
                        cohort,
                        0,
                        parent.precision.ROLES.index(role),
                        rep,
                    ]
                )
            ).normal(size=first[role].shape)
            for rep in (1, 2, 3)
        )
        for role in REPEATED
    }


def _measure(observed, sigma):
    return parent._PilotMeasurement(
        parent.raw.measure(observed),
        {
            "sharp": parent.precision.sharp.moment_bounds(
                observed, sigma=sigma, delta=parent.precision.DELTA
            )
        },
        parent.k.HASH(observed),
    )


def _raw_channels(probes, first, extras=()):
    """Average independent, co-registered raw vectors, not their nonlinear F4s."""
    arrays = [probes + parent.SIGMA * n for n in (first, *extras)]
    first_channel = _measure(arrays[0], parent.SIGMA)
    collection = {1: (first_channel, [first_channel.digest])}
    if extras:
        if len(extras) != 3:
            raise ValueError("four registered raw observations required")
        pooled = _measure(np.mean(arrays, axis=0), parent.SIGMA / 2)
        collection[4] = (
            pooled,
            [first_channel.digest, *[parent.k.HASH(x) for x in arrays[1:]]],
        )
    return collection


def _decompose(result, reference):
    if result is None or result["coefficient_radii"] is None:
        return None
    values = {
        "on": result["coefficient_noise_radii"][0],
        "reference": reference["radii"][0],
        "disagreement": reference["row_disagreement"][0],
        "witness": reference["witness_radii"][0],
        "numerical": reference["numerical_margin"],
        "rc": result["coefficient_radii"][0],
    }
    # on already includes the polynomial fit's numerical allowance.
    if not (
        isclose(
            values["rc"], values["on"] + values["reference"], rel_tol=1e-14, abs_tol=0
        )
        and isclose(
            values["reference"],
            values["disagreement"] + values["witness"] + values["numerical"],
            rel_tol=1e-14,
            abs_tol=0,
        )
    ):
        raise ValueError("constant disk does not match inherited radius accounting")
    return values


def _constant_only(base, donor, *, original=False):
    anchor = bound.extract(base)
    candidate = bound.extract(donor)
    if anchor["status"] not in bound.prior.RESOLVED:
        return (anchor if original else bound.extract(None)), "baseline:" + anchor[
            "status"
        ]
    if candidate["status"] not in bound.prior.RESOLVED:
        return bound.extract(None), "donor:" + candidate["status"]
    if (
        anchor["orientation"] is None
        or candidate["orientation"] != anchor["orientation"]
    ):
        return bound.extract(None), "branch-mismatch"
    if candidate["c"] is None or candidate["rc"] is None:
        return bound.extract(None), "donor-constant-unavailable"
    return {**anchor, "c": candidate["c"], "rc": candidate["rc"]}, "eligible"


def _inference(channel, checks):
    ref, budget, _, ext, site = checks
    if not (ext["supported"] and site["supported"]):
        return None
    return parent.k.infer(
        channel.values["F4"], ref, budget, channel.bounds["sharp"]["F4"]
    )


def _receipt(result, checks):
    _, budget, _, ext, site = checks
    return {
        "status": result["status"] if result is not None else "withheld",
        "reason": result["reason"]
        if result is not None
        else (
            "witness_transfer_mismatch"
            if not ext["supported"]
            else "site_transfer_mismatch"
        ),
        "orientation": result["orientation"] if result is not None else None,
        "readout_seal": result["readout_seal_sha256"] if result is not None else None,
        "external_ok": ext["supported"],
        "site_ok": site["supported"],
        "external_seal": ext["transfer_seal_sha256"],
        "site_seal": site["site_seal_sha256"],
        "budget_seal": budget["budget_seal_sha256"],
    }


def pilot_rows(cohort):
    first = parent._noises(cohort, 0)
    extras = _extra_noises(cohort, first)
    channels = {}
    backgrounds = ("ref", "witness", "diagonal", "off")
    for role, coords in zip(
        backgrounds,
        (
            parent.raw.CROSS,
            parent.raw.CROSS,
            parent.raw.transfer.COORDS,
            parent.precision.site.COORDS,
        ),
        strict=True,
    ):
        probes = parent.raw.parent.predecessor.prior.background_probes(
            coords + np.zeros(2)
        )
        channels[role] = _raw_channels(probes, first[role], extras.get(role, ()))
    checks = {
        n: parent.precision.checks(
            [channels[r][n if r in ("ref", "witness") else 1][0] for r in backgrounds],
            "sharp",
            "F4",
        )
        for n in (1, 4)
    }
    rows = []
    for f in parent.FIXTURES:
        geometry = parent.raw.parent.predecessor.geometry(cohort, f)
        probes, _ = parent.raw.parent.predecessor.observe(
            parent.k.SUPPORT, geometry, 0.10
        )
        channels["on"] = _raw_channels(probes, first["on"], extras["on"])
        arms = {}
        for arm in ARMS:
            nref = 4 if arm in ("both4", "ref4") else 1
            non = 4 if arm in ("both4", "on4") else 1
            selected = {
                role: channels[role][
                    non if role == "on" else nref if role in ("witness", "ref") else 1
                ]
                for role in parent.precision.ROLES
            }
            result = _inference(selected["on"][0], checks[nref])
            if arm == "base":
                anchor = result
            pilot, why = _constant_only(anchor, result, original=arm == "base")
            arms[arm] = {
                "pilot": pilot,
                "eligibility": why,
                "budget": _decompose(result, checks[nref][1]),
                "receipt": {
                    "baseline": _receipt(anchor, checks[1]),
                    "donor": _receipt(result, checks[nref]),
                    "raw_sha256": {k: v[1] for k, v in selected.items()},
                    "used_sha256": {k: v[0].digest for k, v in selected.items()},
                },
            }
        rows.append({"token": parent.token(cohort, f), "arms": arms})
    return sorted(rows, key=lambda r: r["token"])
