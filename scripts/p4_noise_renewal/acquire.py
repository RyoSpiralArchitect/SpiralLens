"""Two separate acquisition phases for the 36 → 48 measurement-noise fork."""

import numpy as np

from p4_blind_forecast import panel as archive
from p4_zero_persistence import acquire as parent
from p4_transfer_frontier import analysis as reader

from .reliability import ARMS

RAW = parent.parent
ROLES = parent.ROLES
RADII = parent.RADII[:-1]
STATES = RAW.STATES
SIDES = parent.SIDES
FIXTURES = RAW.FIXTURES
FRESH_STAGE = 3


def fresh_noises(c):
    return {
        role: np.random.default_rng(
            np.random.SeedSequence([parent.NAMESPACE, c, FRESH_STAGE, 0, i])
        ).normal(size=(n, 128, 3))
        for i, (role, n) in enumerate(zip(ROLES, (5, 5, 4, 25, 25), strict=True))
    }


def _hashes(noise):
    return {key: RAW.k.HASH(a) for key, a in noise.items()}


def _channels(geometry, noise):
    return {
        f: RAW.precision.acquire(
            parent.SIM.observe(RAW.k.SUPPORT, g, 0.10), noise["on"], RAW.SIGMA
        )
        for f, g in geometry.items()
    }


def _geometry(c):
    return {f: parent.SIM.geometry(c, f) for f in FIXTURES}


def single(status):
    return {reader.ONE: "one", reader.TWO: "split"}.get(status, "unknown")


def blank(status):
    if status in (reader.EXTERNAL_VETO, reader.SITE_VETO, "common_mode_unidentified"):
        return "unavailable"
    if status not in reader.OUTCOMES:
        raise ValueError("unknown zero status")
    return "retained" if status == reader.ZERO else "failed"


def membership(history, side):
    statuses = [single(cell["states"][side]["single"]) for cell in history]
    return {
        "history": "split"
        if "split" in statuses
        else "incomplete"
        if "unknown" in statuses
        else "at_risk",
        "first_split": RADII[statuses.index("split")] if "split" in statuses else None,
        "incomplete": "unknown" in statuses,
        "group": blank(history[-1]["states"][side]["zero"]),
    }


def _controls(rows):
    block = {r["fixture"]: r for r in rows}
    one, z = block["double"], block["zero"]
    return {
        "external_ok": one["external_ok"],
        "site_ok": one["site_ok"],
        "single": one["status"],
        "lower": one["lower"],
        "zero": z["status"],
        "reason": z["zero_diagnostic"]["reason"],
        "misses": {
            f: [k for k in ROLES if not row["roles_covered"][k]]
            for f, row in block.items()
            if not all(row["roles_covered"].values())
        },
    }


def prefix(c):
    """Never call the endpoint or generate stage-3 noise here."""
    geometry = _geometry(c)
    offsets = parent.displacements(c, 0)
    noise = parent.noises(c, 0, 1)
    on = _channels(geometry, noise)
    history = []
    for r in RADII:
        d = offsets[r]
        rows = parent._evaluation_rows(c, d, noise, geometry, on)
        history.append(
            {
                "micro": r,
                "offset": [d.real, d.imag],
                "rows_sha256": archive.digest(archive.canonical(rows)),
                "states": {
                    s: _controls([v for v in rows if v["state"] == s]) for s in STATES
                },
            }
        )
    pilot_noise = parent.noises(c, 0, 2)
    channel = RAW._measure_pilot(
        parent.SIM.prior.background_probes(RAW.k.SUPPORT), pilot_noise["on"]
    )
    pilot = parent._blank(channel, pilot_noise, offsets[36])
    return {
        "cohort": c,
        "history": history,
        "theta": float(geometry["pair-d160"]["angle"]),
        "groups": {s: membership(history, s) for s in SIDES},
        "noise": _hashes(noise),
        "on": {f: ch.digest for f, ch in on.items()},
        "blank_noise": _hashes(pilot_noise),
        "pilot": pilot,
    }


def endpoint(c):
    geometry = _geometry(c)
    d = parent.displacements(c, 0)[48]
    arms = {}
    for name in ARMS:
        noise = parent.noises(c, 0, 1) if name == "shared" else fresh_noises(c)
        arms[name] = {
            "noise": _hashes(noise),
            "rows": parent._evaluation_rows(
                c, d, noise, geometry, _channels(geometry, noise)
            ),
        }
    return {"cohort": c, "micro": 48, "offset": [d.real, d.imag], "arms": arms}
