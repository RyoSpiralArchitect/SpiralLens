"""Crossed background directions, with independent role noise at each read."""

from math import cos, pi, sin

import numpy as np

from p4_blind_forecast import acquire as parent
from p4_constant_repeat import acquire as repeat
from p4_direction_projection import bound
from p4_zero_survival import forecast

NAMESPACE = 20261226
RADII = (0, 3, 6, 9, 12, 18, 24, 36, 48)
SLOTS = (0, 1)
SIDES = forecast.SIDES
ROLES = parent.precision.ROLES
SIM = parent.raw.parent.predecessor


def displacements(cohort, slot):
    if slot not in SLOTS:
        raise ValueError("invalid direction slot")
    rng = np.random.default_rng(np.random.SeedSequence([NAMESPACE, cohort, 0, slot]))
    phase = 2 * pi * rng.random()
    unit = complex(cos(phase), sin(phase))
    return {r: r * 1e-6 * unit if r else 0j for r in RADII}


def noises(cohort, slot, stage):
    if slot not in SLOTS or stage not in (1, 2):
        raise ValueError("invalid measurement slot or stage")
    if not slot:
        return (
            parent._noises(cohort, 1) if stage == 1 else forecast._zero_noises(cohort)
        )
    return {
        role: np.random.default_rng(
            np.random.SeedSequence([NAMESPACE, cohort, stage, slot, idx])
        ).normal(size=(n, 128, 3))
        for idx, (role, n) in enumerate(zip(ROLES, (5, 5, 4, 25, 25), strict=True))
    }


def _subjects(cohort):
    # One common pre-displacement calibration; slot and radius are never inputs.
    return [
        {
            "token": record["token"],
            **data,
            **{s: bound.projected(data["pilot"], parent.command(s)) for s in SIDES},
        }
        for record in repeat.pilot_rows(cohort)
        for data in (record["arms"]["both4"],)
    ]


def _blank(channel, noise, d):
    backgrounds = parent._backgrounds(d, noise, pilot=True)
    checks = parent.precision.checks(backgrounds, "sharp", "F4")
    result = repeat._inference(channel, checks)
    receipt = repeat._receipt(result, checks)
    receipt["observed_sha256"] = {
        role: acq.digest
        for role, acq in zip(
            ROLES, (*backgrounds[:3], channel, backgrounds[3]), strict=True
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
        **{s: forecast.zero_forecast(measured, parent.command(s)) for s in SIDES},
    }


def cohort_pilot(cohort):
    subjects = _subjects(cohort)
    probes = SIM.prior.background_probes(parent.k.SUPPORT)
    blanks = []
    for j in SLOTS:
        noise = noises(cohort, j, 2)
        channel = parent._measure_pilot(probes, noise["on"])
        for r, d in displacements(cohort, j).items():
            blank = _blank(channel, noise, d)
            blanks.append(
                {
                    "slot": j,
                    "micro": r,
                    "offset_hash": parent.k.HASH(np.array([d.real, d.imag])),
                    "blank": blank,
                    "screened": {
                        s: [
                            forecast.screen(x[s]["robust"], blank[s]["label"])
                            for x in subjects
                        ]
                        for s in SIDES
                    },
                }
            )
    return {"key": parent.token(cohort, "zero"), "subjects": subjects, "blanks": blanks}


def _evaluation_rows(cohort, d, noise, geometry, on):
    """The parent's evaluation, with d added only at the raw background source."""
    theta = float(geometry["pair-d160"]["angle"])
    rows = []
    for state in parent.STATES:
        b = parent.command(state)
        bgs = parent._backgrounds(d + b, noise, pilot=False)
        ref, budget, wf, external, site = parent.precision.checks(bgs, "sharp", "F4")
        ext_ok, site_ok = external["supported"], site["supported"]
        for fixture, channel in on.items():
            result, score = parent.frontier._counterfactual(
                channel, geometry[fixture], ref, budget, wf, ext_ok
            )
            readout, scored = (result, score) if ext_ok and site_ok else ({}, {})
            status = readout.get(
                "status",
                "site_transfer_mismatch" if ext_ok else "witness_transfer_mismatch",
            )
            coverage = {
                r: acq.error_ratio("sharp", "F4") <= 1.0
                for r, acq in zip(ROLES, (*bgs[:3], channel, bgs[3]), strict=True)
            }
            rows.append(
                {
                    "token": parent.token(cohort, fixture),
                    "cohort": cohort,
                    "fixture": fixture,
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
                    "zero_diagnostic": parent._zero_diagnostic(
                        readout, status, coverage
                    )
                    if fixture == "zero"
                    else None,
                    "background_hashes": [x.digest for x in bgs[:3]],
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


def cohort_evaluation(cohort):
    geometry = {f: SIM.geometry(cohort, f) for f in parent.FIXTURES}
    clean = {f: SIM.observe(parent.k.SUPPORT, g, 0.10) for f, g in geometry.items()}
    cells = []
    for j in SLOTS:
        noise = noises(cohort, j, 1)
        on = {
            f: parent.precision.acquire(probes, noise["on"], parent.SIGMA)
            for f, probes in clean.items()
        }
        for r, d in displacements(cohort, j).items():
            cells.append(
                {
                    "slot": j,
                    "micro": r,
                    "offset": [d.real, d.imag],
                    "rows": _evaluation_rows(cohort, d, noise, geometry, on),
                }
            )
    return {"cohort": cohort, "cells": cells}
