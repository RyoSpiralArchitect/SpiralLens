"""Cohort-paired resolution, transfer and truth accounting on the frozen grid."""

from collections import Counter, defaultdict
from math import isfinite
from typing import NamedTuple

from .acquire import FIXTURES, SIGMAS, STATES

ROLES = ("ref", "witness", "diagonal", "on", "off")
ONE = "one_not_excluded"
TWO = "two_required_in_family"
ZERO = "zero_not_excluded"
EXTERNAL_VETO = "witness_transfer_mismatch"
SITE_VETO = "site_transfer_mismatch"
OUTCOMES = {
    ONE,
    TWO,
    ZERO,
    "curvature_unresolved",
    "out_of_family",
    "common_mode_unidentified",
    "observation_model_mismatch",
}


class Observation(NamedTuple):
    status: str
    external_status: str
    external_ok: bool
    site_ok: bool
    center: bool | None
    separation: bool | None
    role_hits: tuple


def _observe(row):
    ext, site = row["external_ok"], row["site_ok"]
    if type(ext) is not bool or type(site) is not bool:
        raise ValueError("transfer decisions must be boolean")
    status, external = row["status"], row["external_status"]
    if (ext and external not in OUTCOMES) or (not ext and external != EXTERNAL_VETO):
        raise ValueError("invalid external-only status")
    if status != (external if ext and site else SITE_VETO if ext else EXTERNAL_VETO):
        raise ValueError("combined status inconsistent with gate")
    low, high = row["lower"], row["upper"]
    if status in (ONE, TWO):
        if (
            not all(type(x) in (float, int) and isfinite(x) for x in (low, high))
            or not 0 <= low <= high
            or (low > 0) != (status == TWO)
        ):
            raise ValueError("invalid separation interval or decision")
    elif low is not None or high is not None:
        raise ValueError("unavailable readout carries interval")
    center, separation = row["center_covered"], row["separation_covered"]
    if low is None or row["fixture"] == "zero":
        if center is not None or separation is not None:
            raise ValueError("unscorable readout carries truth scores")
    elif type(center) is not bool or type(separation) is not bool:
        raise ValueError("quadratic interval lacks truth scores")
    roles = row["roles_covered"]
    if set(roles) != set(ROLES) or not all(type(v) is bool for v in roles.values()):
        raise ValueError("five boolean role scores required")
    return Observation(
        status, external, ext, site, center, separation, tuple(roles[r] for r in ROLES)
    )


def _fixture_summary(obs):
    return {
        "statuses": dict(sorted(Counter(o.status for o in obs).items())),
        "external_statuses": dict(
            sorted(Counter(o.external_status for o in obs).items())
        ),
        "intervals": sum(o.status in (ONE, TWO) for o in obs),
        "center_scored": sum(o.center is not None for o in obs),
        "center_misses": sum(o.center is False for o in obs),
        "separation_scored": sum(o.separation is not None for o in obs),
        "separation_misses": sum(o.separation is False for o in obs),
        "all_roles_covered": sum(all(o.role_hits) for o in obs),
        "role_misses": {
            role: sum(not o.role_hits[i] for o in obs) for i, role in enumerate(ROLES)
        },
    }


def _cell(sigma, amp, follow, blocks):
    fixtures = {f: _fixture_summary([b[f] for b in blocks]) for f in FIXTURES}
    external_pass = site_pass = admitted = jointly_covered = 0
    joint = Counter()
    for b in blocks:
        one, zero = b["double"], b["zero"]
        if any(
            (o.external_ok, o.site_ok) != (one.external_ok, one.site_ok)
            for o in b.values()
        ):
            raise ValueError("shared transfer decision changed across fixtures")
        external_pass += one.external_ok
        site_pass += one.site_ok
        admitted += one.external_ok and one.site_ok
        jointly_covered += all(all(o.role_hits) for o in b.values())
        controls = (
            one.status == ONE and one.center and one.separation and zero.status == ZERO
        )
        for pair in ("pair-d160", "reverse-d160"):
            o = b[pair]
            if controls and o.status == TWO and o.center and o.separation:
                joint[pair] += 1

    def count(f, status):
        return fixtures[f]["statuses"].get(status, 0)

    return {
        "sigma": sigma,
        "amp": amp,
        "follow": follow,
        "cohorts": len(blocks),
        "external_pass": external_pass,
        "site_pass": site_pass,
        "admitted": admitted,
        "withheld": len(blocks) - admitted,
        "single_false_splits": count("double", TWO),
        "single_retains_one": count("double", ONE),
        "zero_retained": count("zero", ZERO),
        "forward_two": count("pair-d160", TWO),
        "reverse_two": count("reverse-d160", TWO),
        "joint_forward": joint["pair-d160"],
        "joint_reverse": joint["reverse-d160"],
        "all_fixtures_roles_covered": jointly_covered,
        "fixtures": fixtures,
    }


def summarize(rows, *, cohorts):
    """Require one full grid per expected cohort; yield uses all expected cohorts."""
    cohort_ids = tuple(cohorts)
    expected = set(cohort_ids)
    if (
        not expected
        or len(expected) != len(cohort_ids)
        or any(type(c) is not int for c in cohort_ids)
    ):
        raise ValueError("expected distinct integer cohort IDs")
    states, sigmas, fixtures = set(STATES), set(SIGMAS), set(FIXTURES)
    cells = defaultdict(dict)
    n = 0
    for r in rows:
        c, s, a, f, fixture = (
            r[k] for k in ("cohort", "sigma", "amp", "follow", "fixture")
        )
        if (
            any(type(i) is not int for i in (c, a, f))
            or c not in expected
            or s not in sigmas
            or (a, f) not in states
            or fixture not in fixtures
        ):
            raise ValueError("row outside registered grid")
        block = cells[s, a, f].setdefault(c, {})
        if fixture in block:
            raise ValueError("duplicate fixture in cohort cell")
        block[fixture] = _observe(r)
        n += 1
    if n != len(expected) * len(states) * len(sigmas) * len(fixtures):
        raise ValueError("incomplete registered grid")
    return {
        "cohort_count": len(expected),
        "row_count": n,
        "cells": [
            _cell(*key, list(blocks.values())) for key, blocks in sorted(cells.items())
        ],
    }
