"""Paired cohort accounting for the precision calibration experiment."""

from collections import Counter, defaultdict
import math
from statistics import median


ROLES = ("ref", "witness", "diagonal", "on", "off")
HYPOTHESES = ("F2", "F4")
POLICIES = ("baseline", "sharp")
GATES = ("external", "site")
PAIR_REQUIRED = "two_required_in_family"
PRIMARY = {(1e-5, "pair-d080"), (1e-4, "pair-d160")}
F2_FIELDS = (
    "status",
    "external_ok",
    "site_ok",
    "lower",
    "upper",
    "center_covered",
    "separation_covered",
    "readout_seal",
    "roles_covered",
    "max_ratio",
)


def _available(row):
    return row["lower"] is not None


def _validate(row):
    low, high = row["lower"], row["upper"]
    if (low is None) != (high is None):
        raise ValueError("incomplete interval")
    if low is not None and not (0 <= low <= high and math.isfinite(high)):
        raise ValueError("invalid separation interval")
    if row["status"] == PAIR_REQUIRED and (low is None or low <= 0):
        raise ValueError("two-required decision needs strictly positive lower bound")
    roles = row["roles_covered"]
    if set(roles) != set(ROLES) or any(type(roles[k]) is not bool for k in ROLES):
        raise ValueError("five boolean role scores required")
    if not all(type(row[k]) is bool for k in ("external_ok", "site_ok")):
        raise ValueError("boolean transfer scores required")
    if not math.isfinite(row["max_ratio"]) or row["max_ratio"] < 0:
        raise ValueError("invalid evaluation error ratio")
    passed = row["external_ok"] and (row["gate"] == "external" or row["site_ok"])
    if not passed and (low is not None or row["readout_seal"] is not None):
        raise ValueError("vetoed record carries inference")
    for k in ("center_covered", "separation_covered"):
        if row[k] is not None and (low is None or type(row[k]) is not bool):
            raise ValueError("invalid truth coverage score")


def summarize(rows):
    """Require matched hypotheses, radius policies and gate policies for each block."""
    cells = defaultdict(list)
    blocks = defaultdict(dict)
    transfer_results = defaultdict(dict)
    expected = {(h, p, g) for h in HYPOTHESES for p in POLICIES for g in GATES}
    for row in rows:
        _validate(row)
        c, s, m, f = (row[k] for k in ("cohort", "sigma", "mode", "fixture"))
        h, p, g = (row[k] for k in ("h", "policy", "gate"))
        key = (h, p, g)
        block = blocks[c, s, m, f]
        if key not in expected or key in block:
            raise ValueError("unknown or duplicate paired observation")
        block[key] = row
        cells[s, m, f, h, p, g].append(row)
        checks = transfer_results[s, m, h, p]
        result = row["external_ok"], row["site_ok"]
        if checks.setdefault(c, result) != result:
            raise ValueError("shared background test changed across views")
    if not blocks:
        raise ValueError("empty calibration panel")

    primary = defaultdict(list)
    identity = defaultdict(Counter)
    joint = defaultdict(list)
    for (_c, s, m, f), block in blocks.items():
        if block.keys() != expected:
            raise ValueError("incomplete paired observation")
        for p in POLICIES:
            roles = {}
            for h in HYPOTHESES:
                scores = block[h, p, "external"]["roles_covered"]
                if scores != block[h, p, "site"]["roles_covered"]:
                    raise ValueError("gate changed the acquired role coverage")
                roles[h] = scores
            joint[s, m, f, p].append(roles)
        for g in GATES:
            a, b = (block["F2", p, g] for p in POLICIES)
            equal = all(a[key] == b[key] for key in F2_FIELDS)
            identity[s, m, f, g]["matched"] += 1
            identity[s, m, f, g]["different"] += int(not equal)
            if m == "nominal" and (s, f) in PRIMARY:
                primary[s, f, g].append(tuple(block["F4", p, g] for p in POLICIES))

    cell_counts = []
    for (s, m, f, h, p, g), rr in sorted(cells.items()):
        statuses = Counter(r["status"] for r in rr)
        available = sum(map(_available, rr))
        cell_counts.append(
            dict(
                sigma=s,
                mode=m,
                fixture=f,
                h=h,
                policy=p,
                gate=g,
                cohorts=len(rr),
                statuses=dict(sorted(statuses.items())),
                available=available,
                two_required=statuses[PAIR_REQUIRED],
                false_splits=statuses[PAIR_REQUIRED] if f == "double" else None,
                center_scored=sum(r["center_covered"] is not None for r in rr),
                center_misses=sum(r["center_covered"] is False for r in rr),
                separation_scored=sum(r["separation_covered"] is not None for r in rr),
                separation_misses=sum(r["separation_covered"] is False for r in rr),
                max_ratio=max(r["max_ratio"] for r in rr),
            )
        )

    primary_counts = []
    for (s, f, g), pairs in sorted(primary.items()):
        trans = Counter(
            (a["status"] == PAIR_REQUIRED, b["status"] == PAIR_REQUIRED)
            for a, b in pairs
        )
        shared = [(a, b) for a, b in pairs if _available(a) and _available(b)]
        widths = [[r[i]["upper"] - r[i]["lower"] for r in shared] for i in (0, 1)]
        primary_counts.append(
            dict(
                sigma=s,
                fixture=f,
                gate=g,
                h="F4",
                mode="nominal",
                cohorts=len(pairs),
                baseline_available=sum(_available(a) for a, _ in pairs),
                sharp_available=sum(_available(b) for _, b in pairs),
                jointly_available=len(shared),
                neither_two=trans[False, False],
                newly_two=trans[False, True],
                lost_two=trans[True, False],
                both_two=trans[True, True],
                baseline_median_width=median(widths[0]) if shared else None,
                sharp_median_width=median(widths[1]) if shared else None,
            )
        )
    transfer_counts = []
    for (s, m, h, p), results in sorted(transfer_results.items()):
        transfer_counts.append(
            dict(
                sigma=s,
                mode=m,
                h=h,
                policy=p,
                cohorts=len(results),
                external_pass=sum(a for a, _ in results.values()),
                site_pass=sum(b for _, b in results.values()),
                both_pass=sum(a and b for a, b in results.values()),
            )
        )
    coverage_counts = []
    for (s, m, f, p), role_pairs in sorted(joint.items()):
        coverage_counts.append(
            dict(
                sigma=s,
                mode=m,
                fixture=f,
                policy=p,
                cohorts=len(role_pairs),
                jointly_covered=sum(
                    all(all(by_h[h].values()) for h in HYPOTHESES)
                    for by_h in role_pairs
                ),
                role_misses={
                    k: sum(
                        any(not by_h[h][k] for h in HYPOTHESES) for by_h in role_pairs
                    )
                    for k in ROLES
                },
            )
        )
    return {
        "cells": cell_counts,
        "primary": primary_counts,
        "transfers": transfer_counts,
        "role_coverage": coverage_counts,
        "f2_identity": {
            k: sum(c[k] for c in identity.values()) for k in ("matched", "different")
        },
        "row_count": sum(len(block) for block in blocks.values()),
        "cohort_count": len({c for c, *_ in blocks}),
    }
