"""Post-seal scoring of the four prespecified constant-measurement arms."""

from collections import Counter
from math import fsum, isclose, isfinite
from statistics import median

from p4_blind_forecast import acquire as baseline_acquire
from p4_direction_projection import analysis as projection

blind = projection.blind
ARMS = ("base", "on4", "ref4", "both4")
COMPONENTS = ("on", "reference", "disagreement", "witness", "numerical", "rc")


def _close(a, b):
    # Allow only last-place differences in the persisted additions.
    return isclose(a, b, rel_tol=2e-15, abs_tol=0.0)


def _budget(arm):
    if not isinstance(arm.get("pilot"), dict) or not isinstance(
        arm.get("eligibility"), str
    ):
        raise ValueError("measured pilot and eligibility reason required")
    b = arm["budget"]
    rc = arm["pilot"].get("rc")
    if b is None:
        if arm["eligibility"] == "eligible" or rc is not None:
            raise ValueError("usable measured constant lacks budget")
        return
    if (
        type(b) is not dict
        or set(b) != set(COMPONENTS)
        or not all(
            type(v) in (float, int) and isfinite(v) and v >= 0 for v in b.values()
        )
    ):
        raise ValueError("six finite nonnegative budget components required")
    if not (
        _close(b["rc"], b["on"] + b["reference"])
        and _close(
            b["reference"], fsum(b[k] for k in ("disagreement", "witness", "numerical"))
        )
    ):
        raise ValueError("nonadditive constant radius or reference budget")
    if arm["eligibility"] == "eligible" and rc is None:
        raise ValueError("eligible pilot missing its constant radius")
    if rc is not None and (type(rc) not in (int, float) or not _close(b["rc"], rc)):
        raise ValueError("pilot radius and archived budget differ")


def _view(records, arm):
    view = []
    for record in records:
        if set(record["arms"]) != set(ARMS):
            raise ValueError("incomplete or extra arm")
        entry = record["arms"][arm]
        _budget(entry)
        view.append(
            {"token": record["token"], **{s: entry[s] for s in blind.DIRECTIONS}}
        )
    return view


def _median(values):
    values = list(values)
    return (median(values) or 0.0) if values else None


def _describe(rows):
    """Descriptive medians over the forward subjects, never restricted to switches."""
    budgets = [r["budget"] for r in rows if r["budget"] is not None]
    positive = [b for b in budgets if b["rc"] > 0]
    return {
        "subjects": len(rows),
        "available": len(budgets),
        "missing": len(rows) - len(budgets),
        "share_denominator": len(positive),
        "median": {
            **{k: _median(b[k] for b in budgets) for k in COMPONENTS},
            **{
                k + "_share": _median(b[k] / b["rc"] for b in positive)
                for k in ("on", "reference")
            },
        },
        "eligibility": dict(sorted(Counter(r["eligibility"] for r in rows).items())),
    }


def _paired_rc(rows, arm):
    pairs = [
        (r["base"]["budget"]["rc"], r[arm]["budget"]["rc"])
        for r in rows
        if r["base"]["budget"] is not None and r[arm]["budget"] is not None
    ]
    positive = [(x, y) for x, y in pairs if x > 0]
    return {
        "subjects": len(rows),
        "available": len(pairs),
        "missing": len(rows) - len(pairs),
        "fraction_denominator": len(positive),
        "median_absolute_reduction": _median(x - y for x, y in pairs),
        "median_fractional_reduction": _median((x - y) / x for x, y in positive),
    }


def _comparison(arm, views, rows, ids, absolute):
    methods = {"legacy": "base", "projected": arm}
    p = projection._paired(
        {k: views[v] for k, v in methods.items()},
        rows,
        ids,
        {k: absolute[v] for k, v in methods.items()},
    )
    return {
        "base": "base",
        "arm": arm,
        "comparative_status": p["comparative_status"],
        "any_arm_correct_loss": p["any_projected_correct_loss"],
        "by_event_base_arm": p["by_event_legacy_projected"],
        "switches": p["switches"],
        "wrong_direction_calls": {
            v: p["wrong_direction_calls"][k] for k, v in methods.items()
        },
    }


def summarize(forecasts, rows, *, cohorts):
    """No exclusion for abstention, veto or budget miss; same outcomes in every arm."""
    forecasts, rows, ids = list(forecasts), list(rows), tuple(cohorts)
    for r in rows:
        if r["token"] != baseline_acquire.token(r["cohort"], r["fixture"]):
            raise ValueError("token misbound to cohort and fixture")
    views = {a: _view(forecasts, a) for a in ARMS}
    scores = {a: blind.summarize(view, rows, cohorts=ids) for a, view in views.items()}
    base = scores["base"]
    absolute = {a: s["primary"] for a, s in scores.items()}
    pairs = {a: _comparison(a, views, rows, ids, absolute) for a in ARMS[1:]}
    records = {r["token"]: r["arms"] for r in forecasts}
    forward = [records[baseline_acquire.token(c, blind.PAIRS["forward"])] for c in ids]
    return {
        "cohort_count": base["cohort_count"],
        "row_count": base["row_count"],
        "pilot_subject_count": base["pilot_subject_count"],
        "directional_forecast_count": len(ARMS) * base["directional_forecast_count"],
        "transitions": absolute["base"]["transitions"],
        "absolute": absolute,
        "primary": pairs["both4"],
        "attribution": {a: pairs[a] for a in ("on4", "ref4")},
        "forward_budget": {a: _describe([r[a] for r in forward]) for a in ARMS},
        "paired_rc": {a: _paired_rc(forward, a) for a in ARMS[1:]},
        "secondary_by_arm": {a: s["secondary"] for a, s in scores.items()},
        "pilot_calls_by_arm": {
            a: s["pilot_calls_by_direction_fixture"] for a, s in scores.items()
        },
        "evaluation_by_state": base["evaluation_by_state"],
        "zero": base["zero"],
    }
