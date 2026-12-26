"""Finite-panel research metrics. No simulation, file access or reader decisions."""

from math import isfinite

from scipy.special import betaincinv

ARMS = ("shared", "fresh")
GROUPS = ("failed", "retained", "unavailable")
OUTCOMES = ("one", "split", "unknown")
ALPHA = 0.05
GAP_TAIL = ALPHA / 4
LIMIT_TAIL = ALPHA / 12
MIN_GROUP = 200


def bounds(k, n, tail):
    """Exact one-sided lower and upper endpoints, each with error tail."""
    if type(n) is not int or type(k) is not int or not 0 <= k <= n:
        raise ValueError("expected events and opportunities with 0 <= k <= n")
    if type(tail) is not float or not 0 < tail < 0.5:
        raise ValueError("invalid tail probability")
    if not n:
        return None, None
    low = float(betaincinv(k, n - k + 1, tail)) if k else 0.0
    high = float(betaincinv(k + 1, n - k, 1 - tail)) if k < n else 1.0
    if not isfinite(low) or not isfinite(high) or not 0 <= low <= k / n <= high <= 1:
        raise ValueError("invalid proportion bounds")
    return low, high


def _rounded(x):
    # Persist the same decimal precision across special-function builds.
    return round(x, 10) if x is not None else None


def check(k, n, *, upper):
    """One pre-specified development target; never compare rounded values."""
    if type(upper) is not bool:
        raise ValueError("expected an upper or lower limit")
    target = 0.01 if upper else 0.50
    idx = int(upper)
    limit = bounds(k, n, LIMIT_TAIL)[idx]
    passed = None if not n else (limit <= target if upper else limit >= target)
    return {
        "events": k,
        "denominator": n,
        "rate": k / n if n else None,
        "bound": "upper" if upper else "lower",
        "target": target,
        "one_sided_95": _rounded(bounds(k, n, ALPHA)[idx]),
        "simultaneous": _rounded(limit),
        "passed": passed,
    }


def split_risk(results):
    if set(results) - set(OUTCOMES):
        raise ValueError("unrecognized single outcome")
    seen = results.count("one") + results.count("split")
    split = results.count("split")
    unknown = len(results) - seen
    return {
        "n": len(results),
        "split": split,
        "one": seen - split,
        "unknown": unknown,
        "risk": split / seen if seen else None,
        "interval_95": [_rounded(x) for x in bounds(split, seen, ALPHA / 2)],
    }


def verdict(checks, *, missing):
    if not checks or missing or any(c["passed"] is None for c in checks):
        return "unevaluable"
    return "met" if all(c["passed"] for c in checks) else "not_met"


def paired(rows):
    """Each tuple is (36 group, shared outcome, fresh outcome) for one path."""
    tables = {g: {a: dict.fromkeys(OUTCOMES, 0) for a in OUTCOMES} for g in GROUPS}
    for group, shared, fresh in rows:
        if group not in GROUPS or shared not in OUTCOMES or fresh not in OUTCOMES:
            raise ValueError("invalid paired category")
        tables[group][shared][fresh] += 1
    return tables


def contrast(rows, *, incomplete_history):
    """Risk gaps and paired change on one common, pre-endpoint risk set."""
    rows = list(rows)
    if type(incomplete_history) is not bool:
        raise ValueError("missing history flag")
    table = paired(rows)
    groups = {
        g: {
            arm: split_risk([x[i] for x in rows if x[0] == g])
            for i, arm in enumerate(ARMS, 1)
        }
        for g in GROUPS
    }
    gaps = {}
    evaluable = not incomplete_history and not groups["unavailable"]["shared"]["n"]
    positive = {}
    for arm in ARMS:
        a, b = (groups[g][arm] for g in ("failed", "retained"))
        if min(a["n"], b["n"]) < MIN_GROUP or a["unknown"] or b["unknown"]:
            evaluable = False
        gap = lower = None
        if not (a["unknown"] or b["unknown"]) and min(a["n"], b["n"]):
            gap = a["risk"] - b["risk"]
            lower = (
                bounds(a["split"], a["n"], GAP_TAIL)[0]
                - bounds(b["split"], b["n"], GAP_TAIL)[1]
            )
        positive[arm] = lower is not None and lower > 0
        gaps[arm] = {"difference": gap, "simultaneous_lower": _rounded(lower)}
    shared, fresh = (gaps[k]["difference"] for k in ARMS)
    if not evaluable:
        status = "unevaluable"
    elif not positive["shared"]:
        status = "shared_not_reproduced"
    elif not positive["fresh"]:
        status = "renewal_not_supported"
    else:
        status = "persists"
    return {
        "status": status,
        "at_risk": len(rows),
        "incomplete_history": incomplete_history,
        "groups": groups,
        "shared_by_fresh": table,
        "gaps": gaps,
        "fresh_minus_shared": None
        if shared is None or fresh is None
        else fresh - shared,
    }


def envelope(rows, *, incomplete_history):
    """Audit only, never modify a readout or route a future decision.

    One record per at-risk path. Neither pair truth nor the endpoint single
    may enter the live screen. Missing answers never count as reliable.
    """
    rows = list(rows)
    labels = {"group", "live", "single"}
    flags = {"interval_failure", "forward", "reverse", "pair_unknown"}
    if type(incomplete_history) is not bool or any(
        set(r) != labels | flags
        or r["group"] not in GROUPS
        or r["live"] not in GROUPS
        or r["single"] not in OUTCOMES
        or any(type(r[k]) is not bool for k in flags)
        for r in rows
    ):
        raise ValueError("invalid reliability record")
    prior = [r for r in rows if r["group"] == "retained"]
    kept = [r for r in prior if r["live"] == "retained"]
    excluded = [
        r for r in rows if not (r["group"] == "retained" and r["live"] == "retained")
    ]
    incomplete = incomplete_history or any(
        r["group"] == "unavailable" or r["single"] == "unknown" for r in rows
    )
    missing_live = any(r["live"] == "unavailable" or r["pair_unknown"] for r in rows)

    def split_limit(items):
        known = [r for r in items if r["single"] != "unknown"]
        return check(sum(r["single"] == "split" for r in known), len(known), upper=True)

    earlier = split_limit(prior)
    checks = {
        "kept": check(len(kept), len(rows), upper=False),
        "split": split_limit(kept),
        "interval_failure": check(
            sum(r["interval_failure"] for r in kept), len(kept), upper=True
        ),
        **{
            tag: check(sum(r[tag] for r in kept), len(kept), upper=False)
            for tag in ("forward", "reverse")
        },
    }
    return {
        "prior_status": verdict([earlier], missing=incomplete),
        "prior_split": earlier,
        "live_status": verdict(
            list(checks.values()), missing=incomplete or missing_live
        ),
        "live_checks": checks,
        "live_unavailable": sum(r["live"] == "unavailable" for r in rows),
        "pair_unavailable": sum(r["pair_unknown"] for r in rows),
        "single_unavailable": sum(r["single"] == "unknown" for r in rows),
        "excluded": len(excluded),
        "two_outside": {
            tag: sum(r[tag] for r in excluded) for tag in ("forward", "reverse")
        },
    }
