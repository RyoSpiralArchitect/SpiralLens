"""Exploratory only: cross archived 48 blanks without changing any readout.

The target arm supplies all three nonzero fixtures. Only the blank decision
is swapped. A crossed blank also changes its background measurements; this
is NOT an intervention on any single channel. Separately count direction
and two-sign availability on the fresh arm. No forecast or adoption test.
"""

from collections import Counter
import gzip
from hashlib import sha256
import json
from math import acos, degrees, hypot
from pathlib import Path
from statistics import median

BASE = Path(__file__).resolve().parents[2] / "docs/data/p4_noise_renewal"
PREFIX_SHA = "c63eb12232d49454bd1d2b3e71de02c4b8aef7b992542860d59c8b89c5475df7"
ENDPOINT_SHA = "519cb0fd4e91ca827611c842f19911e5c08243d4d6694876d814aeb3dd4b988b"


def _rows(path, digest):
    with path.open("rb") as data:
        h = sha256()
        for chunk in iter(lambda: data.read(1024 * 1024), b""):
            h.update(chunk)
        if h.hexdigest() != digest:
            raise ValueError("expected frozen archive")
        data.seek(0)
        with gzip.GzipFile(fileobj=data, mode="rb") as stream:
            yield from map(json.loads, stream)


def _outcomes(block):
    single = block["double"]
    pairs = block["pair-d160"], block["reverse-d160"]
    if any(
        r["lower"] is None
        or not isinstance(r["center_covered"], bool)
        or not isinstance(r["separation_covered"], bool)
        for r in (single, *pairs)
    ):
        raise ValueError("diagnostic requires the complete observed panel")
    return {
        "split": single["lower"] > 0,
        "interval_failure": any(
            not (r["center_covered"] and r["separation_covered"])
            for r in (single, *pairs)
        ),
        "forward_two": pairs[0]["lower"] > 0,
        "reverse_two": pairs[1]["lower"] > 0,
    }


def _count(groups, arms, side, out):
    blocks = {
        a: {v["fixture"]: v for v in arm["rows"] if v["state"] == side}
        for a, arm in arms.items()
    }
    zeros = {}
    for a, block in blocks.items():
        z = block["zero"]
        if (
            not all(r["site_ok"] and r["external_ok"] for r in block.values())
            or z["status"] == "common_mode_unidentified"
        ):
            raise ValueError("unexpected missing gate or zero budget")
        zeros[a] = z["status"] == "zero_not_excluded"
    subsets = ["all"]
    if groups[side]["history"] == "at_risk":
        subsets.append("prior_" + groups[side]["group"])
    for target, other in (("fresh", "shared"), ("shared", "fresh")):
        obs = _outcomes(blocks[target])
        for subset in subsets:
            counter = out.setdefault(f"{side}/{target}/{subset}", {})
            for label, admitted in (("same", zeros[target]), ("cross", zeros[other])):
                if label not in counter:
                    counter[label] = Counter(dict.fromkeys(("base", "kept", *obs), 0))
                c = counter[label]
                c["base"] += 1
                if admitted:
                    c["kept"] += 1
                    c.update(obs)


def _angular_counts(p, e, bands, availability, intervals):
    """Stratify after scoring. Never use angle or target truth to choose a sign."""
    dx, dy = e["offset"]
    eligible = []
    sector = {}
    for side in ("plus", "minus"):
        block = {
            r["fixture"]: r for r in e["arms"]["fresh"]["rows"] if r["state"] == side
        }
        z = block["zero"]
        bx, by = z["bx"], z["by"]
        cosine = (dx * bx + dy * by) / (hypot(dx, dy) * hypot(bx, by))
        angle = degrees(acos(max(-1, min(1, cosine))))
        lo = min(5, int(angle / 30)) * 30
        sector[side] = lo
        row = bands[side][str(lo)]
        row["all"] += 1
        prior = p["groups"][side]
        kept = prior["group"] == "retained" and z["status"] == "zero_not_excluded"
        # All-cohort availability depends on controls only. No history of the
        # target, geometric truth, or answer at 48 determines this set.
        if kept:
            eligible.append((side, block))
        if prior["history"] != "at_risk":
            continue
        row["risk"] += 1
        row["failed36"] += prior["group"] == "failed"
        obs = _outcomes(block)
        row["new_split"] += obs["split"]
        if kept:
            row["kept"] += 1
            row["forward_two"] += obs["forward_two"]
            row["reverse_two"] += obs["reverse_two"]
            for fixture in ("double", "pair-d160", "reverse-d160"):
                r = block[fixture]
                intervals[side][fixture].append(
                    (r["lower"], r["upper"], r["center_radius"])
                )

    category = (
        eligible[0][0] if len(eligible) == 1 else "both" if eligible else "neither"
    )
    a = availability[category]
    a["n"] += 1
    a[f"plus_angle_from_{sector['plus']}"] += 1
    if not eligible:
        return
    answers = [_outcomes(block) for _, block in eligible]
    a["any_split"] += any(v["split"] for v in answers)
    a["any_interval_failure"] += any(v["interval_failure"] for v in answers)
    for key in ("forward_two", "reverse_two"):
        a[key + "_all"] += all(v[key] for v in answers)
        a[key + "_any"] += any(v[key] for v in answers)


def _resolution(intervals):
    """Compatibility with a reported distance interval, not a refit or a new injection."""

    def stats(rows):
        if not rows:
            return {"n": 0}
        return {
            "n": len(rows),
            "width_median": median(hi - lo for lo, hi, _ in rows),
            "midpoint_radius_median": median(radius for _, _, radius in rows),
            "minimum_upper": min(hi for _, hi, _ in rows),
            "contains": {
                str(d): sum(lo <= d <= hi for lo, hi, _ in rows)
                for d in (0.0, 0.12, 0.16, 0.20)
            },
        }

    return {
        fixture: {
            "kept": stats(rows),
            "two_required": stats([row for row in rows if row[0] > 0]),
        }
        for fixture, rows in intervals.items()
    }


def audit():
    prefix = _rows(BASE / "pilot" / "forecasts.jsonl.gz", PREFIX_SHA)
    endpoints = _rows(BASE / "evaluation" / "cohorts.jsonl.gz", ENDPOINT_SHA)
    out = {}
    intervals = {
        s: {f: [] for f in ("double", "pair-d160", "reverse-d160")}
        for s in ("plus", "minus")
    }
    fields = (
        "all",
        "risk",
        "failed36",
        "new_split",
        "kept",
        "forward_two",
        "reverse_two",
    )
    bands = {
        side: {str(lo): Counter(dict.fromkeys(fields, 0)) for lo in range(0, 180, 30)}
        for side in ("plus", "minus")
    }
    sectors = [f"plus_angle_from_{i}" for i in range(0, 180, 30)]
    availability = {
        k: Counter(dict.fromkeys(sectors, 0))
        for k in ("neither", "plus", "minus", "both")
    }
    for i, p, e in zip(range(24100, 28196), prefix, endpoints, strict=True):
        if p["cohort"] != i or e["cohort"] != i:
            raise ValueError("expected the original cohort pairing")
        for side in ("plus", "minus"):
            _count(p["groups"], e["arms"], side, out)
        _angular_counts(p, e, bands, availability, intervals)
    return {
        "swap": out,
        "angle_lower_deg": bands,
        "available_signs": availability,
        "fresh_live_resolution": {
            s: _resolution(rows) for s, rows in intervals.items()
        },
    }


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
