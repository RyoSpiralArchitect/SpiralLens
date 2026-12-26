"""Score the same sealed risk set against both endpoints, without new draws."""

from collections import Counter

from p4_blind_forecast import analysis as blind, panel as archive
from p4_transfer_frontier import analysis as reader

from . import acquire as acq, reliability as audit


def _states(raw):
    block = {s: {} for s in acq.STATES}
    for row in raw:
        obs = reader._observe(row)
        if row["fixture"] == "zero":
            blind._zero_details(row)
        elif obs.separation is not None:
            target = 0 if row["fixture"] == "double" else 0.16
            if obs.separation != (row["lower"] <= target <= row["upper"]):
                raise ValueError("incorrect separation score")
        block[row["state"]][row["fixture"]] = obs
    return block


def _record(group, block):
    single = block["double"]
    pairs = [block[f] for f in ("pair-d160", "reverse-d160")]
    return {
        "group": group,
        "live": acq.blank(block["zero"].status),
        "single": acq.single(single.status),
        "pair_unknown": any(p.status not in (reader.ONE, reader.TWO) for p in pairs),
        "interval_failure": not all(
            x.center is True and x.separation is True for x in [single, *pairs]
        ),
        "forward": pairs[0].status == reader.TWO,
        "reverse": pairs[1].status == reader.TWO,
    }


def _outcome_counts(rows):
    return {key: sum(r["single"] == key for r in rows) for key in audit.OUTCOMES}


def _control_overlaps(rows):
    return {
        "by_live_zero": {
            g: _outcome_counts([r for r in rows if r["live"] == g])
            for g in audit.GROUPS
        },
        "by_pilot": {
            g: _outcome_counts([r for r in rows if r["warning"] == g])
            for g in acq.parent.forecast.ZERO_LABELS
        },
    }


def _cell(blocks):
    cell = reader._cell(acq.RAW.SIGMA, None, None, blocks)
    del cell["amp"], cell["follow"]
    return {**cell, "radius_micro": 48}


def _side(prefix, grid, side):
    groups = [p["groups"][side] for p in prefix]
    risk = [i for i, x in enumerate(groups) if x["history"] == "at_risk"]
    records = {
        arm: [_record(groups[i]["group"], grid[arm][side][i]) for i in risk]
        for arm in audit.ARMS
    }
    pairs = [
        (a["group"], a["single"], b["single"])
        for a, b in zip(records["shared"], records["fresh"], strict=True)
    ]

    def compare(start, stop):
        return audit.contrast(
            [row for i, row in zip(risk, pairs, strict=True) if start <= i < stop],
            incomplete_history=any(x["incomplete"] for x in groups[start:stop]),
        )

    n = len(groups)
    primary = compare(0, n)
    kept = _cell(
        [
            grid["fresh"][side][i]
            for i, r in zip(risk, records["fresh"], strict=True)
            if r["group"] == "retained" and r["live"] == "retained"
        ]
    )
    return {
        "prefix": dict(Counter(x["history"] for x in groups)),
        "first_split_through_36": dict(
            Counter(
                str(x["first_split"]) for x in groups if x["first_split"] is not None
            )
        ),
        "primary": primary,
        "halves": [compare(0, n // 2), compare(n // 2, n)],
        "envelope": audit.envelope(
            records["fresh"], incomplete_history=primary["incomplete_history"]
        ),
        "kept_fresh": kept,
        "joint_per_at_risk": {
            k: kept["joint_" + k] / len(risk) if risk else None
            for k in ("forward", "reverse")
        },
        "at_risk_overlaps": {
            arm: _control_overlaps(
                [
                    {**row, "warning": prefix[i]["pilot"][side]["label"]}
                    for i, row in zip(risk, records[arm], strict=True)
                ]
            )
            for arm in audit.ARMS
        },
    }


def summarize(prefix, endpoints):
    grid = {a: {s: [] for s in acq.STATES} for a in audit.ARMS}
    for p, e in zip(prefix, endpoints, strict=True):
        if p["cohort"] != e["cohort"]:
            raise ValueError("unpaired history")
        for a in audit.ARMS:
            rows = e["arms"][a]["rows"]
            archive.validate_block(p["cohort"], rows)
            for st, block in _states(rows).items():
                grid[a][st].append(block)
    sides = {s: _side(prefix, grid, s) for s in acq.SIDES}
    overall = {}
    for label in ("prior_status", "live_status"):
        statuses = [sides[s]["envelope"][label] for s in acq.SIDES]
        overall[label] = (
            "unevaluable"
            if "unevaluable" in statuses
            else ("met" if statuses == ["met", "met"] else "not_met")
        )
    return {
        "cohorts": len(prefix),
        "primary": sides["plus"]["primary"]["status"],
        "reliability": overall,
        "risk_by_side": sides,
        "all_endpoints": {
            a: {s: _cell(grid[a][s]) for s in acq.STATES} for a in audit.ARMS
        },
        "scientific_authority": False,
    }
