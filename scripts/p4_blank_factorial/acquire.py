"""One history; a pre-target factorial of zero controls; one fixed target triplet."""

import numpy as np

from p4_noise_renewal import acquire as old
from p4_blind_forecast import panel as archive

from .policy import ARMS, SIDES, decide

source = old.parent
raw = old.RAW
TARGETS = ("double", "pair-d160", "reverse-d160")
STATES, ROLES = old.STATES, old.ROLES
BLANK_STAGE = 4


def replacement(c):
    return {
        role: np.random.default_rng(
            np.random.SeedSequence([source.NAMESPACE, c, BLANK_STAGE, 0, i])
        ).normal(size=(n, 128, 3))
        for i, (role, n) in enumerate(zip(ROLES, (5, 5, 4, 25, 25), strict=True))
    }


def cross(arm, streams):
    if arm not in ARMS:
        raise ValueError("invalid blank arm")
    return {k: streams[arm[0] if k == "on" else arm[1]][k] for k in ROLES}


def _history(c, geometry, offsets, noise):
    on = old._channels(geometry, noise)
    history = []
    for r in old.RADII:
        d = offsets[r]
        rows = source._evaluation_rows(c, d, noise, geometry, on)
        archive.validate_block(c, rows)
        states = {}
        for state in STATES:
            block = [row for row in rows if row["state"] == state]
            rec = old._controls(block)
            rec["exceptions"] = {
                row["fixture"]: {
                    k: row[k]
                    for k in (
                        "status",
                        "center_covered",
                        "separation_covered",
                        "lower",
                        "upper",
                    )
                }
                for row in block
                if row["fixture"] in TARGETS
                and (
                    row["center_covered"] is not True
                    or row["separation_covered"] is not True
                )
            }
            states[state] = rec
        history.append(
            {
                "micro": r,
                "offset": [d.real, d.imag],
                "states": states,
                "rows_sha256": archive.digest(archive.canonical(rows)),
            }
        )
    return history


def _compact(row):
    diag = row["zero_diagnostic"]
    return {
        **row,
        "full_sha256": archive.digest(archive.canonical(row)),
        "zero_diagnostic": {k: diag[k] for k in ("reason", "coefficient_margins")},
    }


def signed(rows):
    return {r["state"]: old.blank(r["status"]) for r in rows if r["state"] in SIDES}


def pilot(c):
    geometry = old._geometry(c)
    offsets = source.displacements(c, 0)
    early = source.noises(c, 0, 1)
    history = _history(c, geometry, offsets, early)
    groups = {s: old.membership(history, s) for s in SIDES}
    prior = {s: groups[s]["group"] for s in SIDES}
    streams = {"S": old.fresh_noises(c), "I": replacement(c)}
    d = offsets[48]
    blanks = {}
    for arm in ARMS:
        noise = cross(arm, streams)
        on = old._channels({"zero": geometry["zero"]}, noise)
        rows = source._evaluation_rows(c, d, noise, geometry, on)
        blanks[arm] = {
            "noise": old._hashes(noise),
            "rows": [_compact(row) for row in rows],
            "decision": decide(prior, signed(rows)),
        }
    return {
        "cohort": c,
        "theta": float(geometry["pair-d160"]["angle"]),
        "history": history,
        "groups": groups,
        "noise": old._hashes(early),
        "micro": 48,
        "offset": [d.real, d.imag],
        "blanks": blanks,
    }


def target(c):
    """No zero or replacement draws; no conditioning on sealed choices."""
    geometry = {f: source.SIM.geometry(c, f) for f in TARGETS}
    d = source.displacements(c, 0)[48]
    noise = old.fresh_noises(c)
    on = old._channels(geometry, noise)
    rows = source._evaluation_rows(c, d, noise, geometry, on)
    return {
        "cohort": c,
        "micro": 48,
        "offset": [d.real, d.imag],
        "noise": old._hashes(noise),
        "rows": rows,
    }
