"""Registered direction forecasts and same-cohort changes on the sharp-F4 panel."""

from collections import defaultdict
from math import cos, isfinite, pi, sin

from p4_transfer_frontier import analysis as parent

STATES = ("nominal", "lab", *(f"r{k}" for k in range(8)))
FIXTURES = ("double", "pair-d160", "reverse-d160", "zero")
READOUTS = ("joint_forward", "joint_reverse", "forward_two", "reverse_two")
SIGNS = ("gain", "loss", "abstain")
EVENTS = ("gain", "loss", "both", "neither")
Q = 160e-6
AMPLITUDE = 125e-6


def _finite(x):
    return type(x) in (float, int) and isfinite(x)


def _registered_vector(state, theta):
    if state == "nominal":
        return 0.0, 0.0
    phase = pi / 7 if state == "lab" else 2 * theta + int(state[1:]) * pi / 4
    return AMPLITUDE * cos(phase), AMPLITUDE * sin(phase)


def forecast(theta, bx, by, *, reverse):
    """Discriminant power change for a *fixed*, injected orientation."""
    phase = (-2 if reverse else 2) * theta
    # Algebraic expansion of |q*exp(i*phase) + B|² - q².
    s = bx**2 + by**2 + 2 * Q * (cos(phase) * bx + sin(phase) * by)
    return "gain" if s > 1e-20 else "loss" if s < -1e-20 else "abstain"


def _flags(block):
    one, zero = block["double"], block["zero"]
    controls = (
        one.status == parent.ONE
        and one.center
        and one.separation
        and zero.status == parent.ZERO
    )
    out = {}
    for tag, fixture in (("forward", "pair-d160"), ("reverse", "reverse-d160")):
        pair = block[fixture]
        detected = pair.status == parent.TWO
        out[tag + "_two"] = detected
        out["joint_" + tag] = bool(
            controls and detected and pair.center and pair.separation
        )
    return out


def _event(before, after):
    if before:
        return "both" if after else "loss"
    return "gain" if after else "neither"


def _counts():
    return dict.fromkeys(EVENTS, 0)


def summarize(rows, *, cohorts):
    """Validate the full paired grid before calculating transition counts."""
    ids = tuple(cohorts)
    if (
        not ids
        or any(type(c) is not int or c < 0 for c in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("expected distinct nonnegative integer cohort IDs")
    expect = set(ids)
    blocks = defaultdict(dict)
    angles, vectors = {}, {}
    misses = {k: set() for k in parent.ROLES}
    n = 0
    for r in rows:
        c, st, f = r["cohort"], r["state"], r["fixture"]
        if (
            type(c) is not int
            or c not in expect
            or st not in STATES
            or f not in FIXTURES
        ):
            raise ValueError("coordinate outside registered grid")
        t, x, y = r["theta"], r["bx"], r["by"]
        if not all(_finite(v) for v in (t, x, y)) or not 0 <= t < pi:
            raise ValueError("invalid pair angle or displacement")
        if t != angles.setdefault(c, t) or (x, y) != vectors.setdefault(
            (c, st), (x, y)
        ):
            raise ValueError("inconsistent within-cohort angle or within-state vector")
        ex, ey = _registered_vector(st, t)
        if max(abs(x - ex), abs(y - ey)) > 1e-15:
            raise ValueError("registered displacement does not match state")
        block = blocks[c, st]
        if f in block:
            raise ValueError("duplicate fixture")
        o = parent._observe(r)
        radius = r["center_radius"]
        if o.status in (parent.ONE, parent.TWO):
            if not _finite(radius) or radius < 0:
                raise ValueError("invalid midpoint radius")
            if f != "zero":
                truth = 0.0 if f == "double" else 0.16
                if o.separation != (r["lower"] <= truth <= r["upper"]):
                    raise ValueError(
                        "separation score inconsistent with injected value"
                    )
        elif radius is not None:
            raise ValueError("unavailable readout carries midpoint radius")
        block[f] = o
        for role, covered in zip(parent.ROLES, o.role_hits, strict=True):
            if not covered:
                misses[role].add(c)
        n += 1
    if n != len(ids) * len(STATES) * len(FIXTURES):
        raise ValueError("incomplete registered grid")

    flags = {k: _flags(b) for k, b in blocks.items()}
    cells = []
    for st in STATES:
        base = parent._cell(60e-6, None, None, [blocks[c, st] for c in ids])
        del base["amp"], base["follow"]
        transitions, predictions = {}, {}
        for name in READOUTS:
            trans = _counts()
            by = {sign: _counts() for sign in SIGNS}
            for c in ids:
                event = _event(flags[c, "nominal"][name], flags[c, st][name])
                sign = forecast(angles[c], *vectors[c, st], reverse="reverse" in name)
                trans[event] += 1
                by[sign][event] += 1
            transitions[name] = trans
            switchers = trans["gain"] + trans["loss"]
            predictions[name] = {
                "by_sign": by,
                "correct_gains": by["gain"]["gain"],
                "correct_losses": by["loss"]["loss"],
                "switchers": switchers,
                "called_switchers": switchers
                - by["abstain"]["gain"]
                - by["abstain"]["loss"],
            }
        cells.append(
            {"state": st, **base, "transitions": transitions, "forecast": predictions}
        )
    direct = _counts()
    for c in ids:
        direct[
            _event(flags[c, "r4"]["joint_forward"], flags[c, "r0"]["joint_forward"])
        ] += 1
    return {
        "cohort_count": len(ids),
        "row_count": n,
        "cells": cells,
        "direct_forward_r4_to_r0": direct,
        "role_miss_cohorts": {k: sorted(ids_) for k, ids_ in misses.items()},
    }
