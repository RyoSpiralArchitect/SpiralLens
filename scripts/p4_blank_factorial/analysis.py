"""One fixed target per cohort and sign. Read sealed votes; never select on truth."""

from collections import Counter
from math import acos, degrees
from statistics import median

from p4_transfer_frontier import analysis as reader

from . import acquire as a, policy
from .policy import ARMS, SIDES

DIRECTIONS = ("forward", "reverse")


def _target(rows):
    single, *pairs = rows
    unknown = any(r["status"] not in (reader.ONE, reader.TWO) for r in rows)
    covered = [
        r["center_covered"] is True and r["separation_covered"] is True for r in rows
    ]
    answer = [
        r["status"] == reader.TWO if r["status"] in (reader.ONE, reader.TWO) else None
        for r in rows
    ]
    out = {
        "unknown": unknown,
        "transfer_veto": not (single["external_ok"] and single["site_ok"]),
        "split": answer[0],
        "interval_failure": not all(covered),
        "single_admits_016": single["lower"] <= 0.16 <= single["upper"]
        if answer[0] is not None
        else None,
    }
    for i, (name, pair) in enumerate(zip(DIRECTIONS, pairs, strict=True), 1):
        out[name] = answer[i]
        out["joint_" + name] = bool(
            answer[0] is False and covered[0] and answer[i] and covered[i]
        )
        out["width_" + name] = pair["upper"] - pair["lower"] if answer[i] else None
    return out


def _angle(p, side):
    z = complex(*p["offset"])
    b = a.raw.command(side)
    cosine = (z * b.conjugate()).real / (abs(z) * abs(b))
    return min(int(degrees(acos(max(-1.0, min(1.0, cosine)))) // 30), 5)


def _cases(p, e):
    return {
        "id": p["cohort"],
        "group": p["groups"],
        "band": {s: _angle(p, s) for s in SIDES},
        "decision": {k: v["decision"] for k, v in p["blanks"].items()},
        "live": {k: a.signed(v["rows"]) for k, v in p["blanks"].items()},
        "target": {
            s: _target([r for r in e["rows"] if r["state"] == s]) for s in SIDES
        },
    }


def _selected(p, arm, mode):
    d = p["decision"][arm]
    if mode == "unique":
        return d["choice"] if d["choice"] in SIDES else None
    return mode if d["fixed"][mode] == "retained" else None


def _rate(n, d):
    return n / d if d else None


def _counts(selected, n):
    selected = list(selected)
    k = len(selected)
    out = {
        "n": n,
        "kept": k,
        "withheld": n - k,
        "unknown": sum(t["unknown"] for t in selected),
        "transfer_veto": sum(t["transfer_veto"] for t in selected),
        "single_unknown": sum(t["split"] is None for t in selected),
        "split": sum(t["split"] is True for t in selected),
        "interval_failure": sum(t["interval_failure"] for t in selected),
        "single_admits_016": sum(t["single_admits_016"] is True for t in selected),
    }
    for name in DIRECTIONS:
        joint = sum(t["joint_" + name] for t in selected)
        widths = [
            t["width_" + name] for t in selected if t["width_" + name] is not None
        ]
        out[name] = sum(t[name] is True for t in selected)
        out[name + "_per_id"] = _rate(out[name], n)
        out[name + "_unknown"] = sum(t[name] is None for t in selected)
        out["joint_" + name] = joint
        out["joint_" + name + "_per_id"] = _rate(joint, n)
        out["median_width_" + name] = median(widths) if widths else None
    return out


def _screen(rows, arm, mode):
    selected, withheld = [], []
    choices = Counter()
    for p in rows:
        d = p["decision"][arm]
        choices[d["choice"] if mode == "unique" else d["fixed"][mode]] += 1
        s = _selected(p, arm, mode)
        if s:
            selected.append(p["target"][s])
        elif mode != "unique":
            withheld.append(p["target"][mode])
    result = _counts(selected, len(rows))
    result.update(
        choices=dict(choices),
        blank_reads=len(rows) * (4 if mode == "unique" else 2),
        selected_triplets=len(selected),
    )
    if mode != "unique":
        result["outside"] = _counts(withheld, len(withheld))
    return result


def _bands(rows, arm, mode):
    side = "plus" if mode == "unique" else mode
    return {
        str(i * 30): _screen([p for p in rows if p["band"][side] == i], arm, mode)
        for i in range(6)
    }


def _comparison(rows, side, arm):
    def flag(p, k, split):
        blank = p["live"][k][side]
        answer = p["target"][side]["split"]
        if blank == "unavailable" or (split and answer is None):
            return None
        return blank == "retained" and (not split or answer)

    return {
        name: policy.paired((flag(p, "SS", split), flag(p, arm, split)) for p in rows)
        for name, split in (("blank", False), ("error", True))
    }


def _side(rows, side):
    risk = [p for p in rows if p["group"][side]["history"] == "at_risk"]
    prior = [p for p in risk if p["group"][side]["group"] == "retained"]
    incomplete = any(p["group"][side]["incomplete"] for p in rows) or any(
        p["group"][side]["group"] == "unavailable" for p in risk
    )
    arms = {}
    for arm in ARMS:
        summary = policy.envelope(
            ((p["decision"][arm]["fixed"][side], p["target"][side]) for p in risk),
            incomplete=incomplete
            or any(p["live"][arm][side] == "unavailable" for p in risk),
        )
        arms[arm] = {
            **summary,
            "comparison": _comparison(prior, side, arm),
            "risk_screen": _screen(risk, arm, side),
            "risk_bands": _bands(risk, arm, side),
            "live_status": dict(Counter(p["live"][arm][side] for p in risk)),
            "all_ids": _screen(rows, arm, side),
            "all_bands": _bands(rows, arm, side),
        }
    # Compute the interaction as an integer contrast on the common set.
    comparisons = [arms[k]["comparison"]["error"] for k in ARMS]
    totals = [t["other_only"] + t["both"] for t in comparisons]
    interaction = (
        None
        if any(t["unknown"] for t in comparisons)
        else _rate(totals[3] - totals[2] - totals[1] + totals[0], len(prior))
    )
    half = len(rows) // 2
    return {
        "risk": len(risk),
        "prior": _counts((p["target"][side] for p in prior), len(prior)),
        "history": dict(Counter(p["group"][side]["history"] for p in rows)),
        "prior_status": dict(Counter(p["group"][side]["group"] for p in risk)),
        "history_or_prior_incomplete": incomplete,
        "all_risk_outcomes": _counts((p["target"][side] for p in risk), len(risk)),
        "arms": arms,
        "halves": [
            _comparison(
                [
                    p
                    for p in part
                    if p["group"][side]["history"] == "at_risk"
                    and p["group"][side]["group"] == "retained"
                ],
                side,
                "IS",
            )
            for part in (rows[:half], rows[half:])
        ],
        "error_interaction": interaction,
    }


def _audit(audit, where, r):
    key = "/".join((where, r["state"], r["fixture"]))
    t = audit.setdefault(key, Counter())
    t["rows"] += 1
    t["status:" + r["status"]] += 1
    if r["zero_diagnostic"]:
        t["reason:" + r["zero_diagnostic"]["reason"]] += 1
    for k, ok in r["roles_covered"].items():
        if not ok:
            t["miss:" + k] += 1
    for k in ("separation_covered", "center_covered"):
        if r[k] is False:
            t["miss:" + k] += 1


def summarize(validated_pairs):
    rows = []
    ids = set()
    audit = {}
    prefix = Counter()
    for p, e in validated_pairs:
        if p["cohort"] in ids or p["cohort"] != e["cohort"]:
            raise ValueError("duplicate or mispaired cohort")
        ids.add(p["cohort"])
        for cell in p["history"]:
            for rec in cell["states"].values():
                for fixture, item in rec["exceptions"].items():
                    for k in ("center_covered", "separation_covered"):
                        if item[k] is not True:
                            prefix[
                                f"{fixture}/{k}/"
                                + ("miss" if item[k] is False else "unknown")
                            ] += 1
        for arm, entry in p["blanks"].items():
            for r in entry["rows"]:
                _audit(audit, arm, r)
        for r in e["rows"]:
            _audit(audit, "target", r)
        rows.append(_cases(p, e))
    sides = {s: _side(rows, s) for s in SIDES}
    plus = sides["plus"]
    primary = policy.primary(
        plus["arms"]["IS"]["comparison"]["error"],
        incomplete=plus["history_or_prior_incomplete"]
        or bool(plus["all_risk_outcomes"]["single_unknown"]),
    )
    verdicts = {}
    for arm in ARMS:
        both = [sides[s]["arms"][arm]["status"] for s in SIDES]
        verdicts[arm] = (
            "unevaluable"
            if "unevaluable" in both
            else "met"
            if both == ["met", "met"]
            else "not_met"
        )
    return {
        "cohorts": len(rows),
        "primary": primary,
        "sides": sides,
        "reliability": verdicts,
        "unique": {
            k: {
                "all_ids": _screen(rows, k, "unique"),
                "all_bands": _bands(rows, k, "unique"),
            }
            for k in ARMS
        },
        "observations": {
            "history": 96 * len(rows),
            "blanks": 12 * len(rows),
            "targets": 9 * len(rows),
        },
        "prefix_exceptions": dict(prefix),
        "endpoints": audit,
        "scientific_authority": False,
    }
