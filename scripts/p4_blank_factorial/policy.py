"""Control-only choices and fixed-ID paired tests. No simulation or filesystem."""

from p4_noise_renewal.reliability import GROUPS, bounds, verdict

ARMS = ("SS", "IS", "SI", "II")  # blank on first, background second
SIDES = ("plus", "minus")
LIMIT_TAIL = 0.025 / (len(ARMS) * len(SIDES) * 5)


def decide(prior, live):
    """Only signed zero categories may be inputs, not risk membership or truth."""
    for mapping in (prior, live):
        if set(mapping) != set(SIDES) or any(v not in GROUPS for v in mapping.values()):
            raise ValueError("need two signed blank categories")
    fixed = {}
    for side in SIDES:
        pair = prior[side], live[side]
        fixed[side] = (
            "unavailable"
            if "unavailable" in pair
            else "retained"
            if pair == ("retained", "retained")
            else "failed"
        )
    passing = [s for s in SIDES if fixed[s] == "retained"]
    choice = (
        "unavailable"
        if "unavailable" in fixed.values()
        else "both"
        if len(passing) == 2
        else passing[0]
        if passing
        else "neither"
    )
    return {"fixed": fixed, "choice": choice}


def _upper_tail(gains, losses):
    # Under the paired null, sum C(d, i) for i <= losses. Keep the exact
    # integer comparison to 1/40 even when the displayed probability is tiny.
    d = gains + losses
    total = term = 1
    for i in range(losses):
        term = term * (d - i) // (i + 1)
        total += term
    return total / (1 << d), total * 40 <= (1 << d)


def paired(observations):
    """Two flags or explicit missing values on every common prior-pass ID."""
    bins = {"neither": 0, "ss_only": 0, "other_only": 0, "both": 0, "unknown": 0}
    for a, b in observations:
        if any(x is not None and type(x) is not bool for x in (a, b)):
            raise ValueError("invalid paired flag")
        if a is None or b is None:
            bins["unknown"] += 1
        else:
            bins[
                ("both" if a else "other_only")
                if b
                else ("ss_only" if a else "neither")
            ] += 1
    n = sum(bins.values())
    diff = bins["other_only"] - bins["ss_only"]
    return {
        **bins,
        "n": n,
        "difference": diff / n if n and not bins["unknown"] else None,
    }


def primary(table, *, incomplete):
    if incomplete or table["unknown"] or table["n"] < 200:
        return {"status": "unevaluable", "p": None}
    p, supported = _upper_tail(table["other_only"], table["ss_only"])
    return {
        "status": "increase_supported" if supported else "increase_not_established",
        "p": p,
    }


def limit(k, n, *, upper):
    target = 0.01 if upper else 0.50
    i = int(upper)
    x = bounds(k, n, LIMIT_TAIL)[i]
    nominal = bounds(k, n, 0.05)[i]
    return {
        "events": k,
        "n": n,
        "rate": k / n if n else None,
        "direction": "upper" if upper else "lower",
        "target": target,
        "ordinary": round(nominal, 10) if n else None,
        "simultaneous": round(x, 10) if n else None,
        "passed": (x <= target if upper else x >= target) if n else None,
    }


def envelope(records, *, incomplete):
    """At-risk units only. Unknown is never a successful non-split or a hold."""
    records = list(records)
    missing = incomplete
    kept = []
    for vote, target in records:
        if vote not in GROUPS:
            raise ValueError("invalid control")
        missing |= vote == "unavailable" or target["unknown"]
        if vote == "retained":
            kept.append(target)
    checks = {"kept": limit(len(kept), len(records), upper=False)}
    for name in ("split", "interval_failure", "forward", "reverse"):
        known = [r[name] for r in kept if r[name] is not None]
        missing |= len(known) != len(kept)
        checks[name] = limit(
            sum(known), len(known), upper=name in ("split", "interval_failure")
        )
    return {"limits": checks, "status": verdict(list(checks.values()), missing=missing)}
