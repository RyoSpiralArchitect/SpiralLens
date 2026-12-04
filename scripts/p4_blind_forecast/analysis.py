"""Post-seal scoring only: pair every measured forecast with independent outcomes."""

from collections import Counter, defaultdict
from math import cos, isclose, pi, sin

from p4_orientation import analysis as prior
from p4_transfer_frontier import analysis as frontier

STATES = ("nominal", "plus", "minus")
DIRECTIONS = STATES[1:]
PAIRS = {"forward": "pair-d160", "reverse": "reverse-d160"}
FIXTURES = prior.FIXTURES
METHODS = ("robust", "point", "oracle")
COEFFS = ("c", "bx", "by", "qxx", "qxy", "qyy")
MIN_EVENTS = 12
ACTIVE = "active-curvature-not-separated-from-zero"
AMBIGUOUS = "orientation-or-denominator-unresolved"


def _vector(st):
    b = {"nominal": 0, "plus": 125e-6, "minus": -125e-6}[st]
    return b * cos(pi / 7), b * sin(pi / 7)


def _token(v):
    if type(v) is not str or not v:
        raise ValueError("nonempty subject token required")
    return v


def _forecasts(forecasts):
    by_token = {}
    for f in forecasts:
        t = _token(f["token"])
        if t in by_token:
            raise ValueError("duplicate sealed subject")
        for direction in DIRECTIONS:
            p = f[direction]
            if any(p[k] not in prior.SIGNS for k in ("point", "robust")):
                raise ValueError("invalid sealed direction forecast")
            if type(p["reason"]) is not str or not p["reason"]:
                raise ValueError("missing pilot decision reason")
            if p["robust"] not in ("abstain", p["point"]):
                raise ValueError("robust call contradicts its point sign")
        by_token[t] = f
    return by_token


def _zero_details(r):
    diag = r["zero_diagnostic"]
    if not isinstance(diag, dict) or not isinstance(diag.get("reason"), str):
        raise ValueError("zero diagnostic and reason required")
    reason, margins = diag["reason"], diag["coefficient_margins"]
    status = r["status"]
    if status in (frontier.EXTERNAL_VETO, frontier.SITE_VETO):
        if reason != status or margins is not None:
            raise ValueError("veto cannot supply zero margins")
    if status == "curvature_unresolved" and reason not in (ACTIVE, AMBIGUOUS):
        raise ValueError("unexpected zero-unresolved reason")
    if margins is None:
        if status not in (
            frontier.EXTERNAL_VETO,
            frontier.SITE_VETO,
            "common_mode_unidentified",
        ):
            raise ValueError("gate-admitted and budgeted zero lacks margins")
        return reason, "unavailable"
    if (
        not isinstance(margins, (list, tuple))
        or len(margins) != len(COEFFS)
        or not all(prior._finite(x) for x in margins)
    ):
        raise ValueError("six finite signed coefficient margins required")
    pattern = "+".join(k for k, v in zip(COEFFS, margins, strict=True) if v < 0)
    if (status == frontier.ZERO and pattern) or (reason == ACTIVE and not pattern):
        raise ValueError("zero decision contradicts signed margins")
    return reason, pattern or "none"


def _grid(rows, expected, by_token):
    blocks, angles, tokens, owners, zeros = defaultdict(dict), {}, {}, {}, {}
    for r in rows:
        c, st, fixture = (r[k] for k in ("cohort", "state", "fixture"))
        if (
            type(c) is not int
            or c < 0
            or (expected is not None and c not in expected)
            or st not in STATES
            or fixture not in FIXTURES
        ):
            raise ValueError("coordinate outside registered grid")
        block = blocks[c, st]
        if fixture in block:
            raise ValueError("duplicate evaluation coordinate")
        token, theta = _token(r["token"]), r["theta"]
        if token not in by_token or token != tokens.setdefault((c, fixture), token):
            raise ValueError("sealed forecast and evaluation tokens differ")
        if (c, fixture) != owners.setdefault(token, (c, fixture)):
            raise ValueError("one token cannot identify different subjects")
        if (
            not prior._finite(theta)
            or not 0 <= theta < pi
            or theta != angles.setdefault(c, theta)
        ):
            raise ValueError("invalid or changing injected axis")
        for k, val in zip(("bx", "by"), _vector(st), strict=True):
            if not prior._finite(r[k]) or not isclose(
                r[k], val, rel_tol=0, abs_tol=1e-18
            ):
                raise ValueError("commanded offset does not match evaluation state")
        o = frontier._observe(r)
        if o.separation is not None:
            target = 0.0 if fixture == "double" else 0.16
            if o.separation != (r["lower"] <= target <= r["upper"]):
                raise ValueError("separation coverage disagrees with injected geometry")
        if fixture == "zero":
            zeros[c, st] = _zero_details(r)
        elif r["zero_diagnostic"] is not None:
            raise ValueError("nonzero fixture carries zero diagnostic")
        block[fixture] = o
    ids = sorted(angles)
    if not ids or (expected is not None and set(ids) != expected):
        raise ValueError("missing registered cohorts")
    if any(set(blocks[c, st]) != set(FIXTURES) for c in ids for st in STATES):
        raise ValueError("incomplete paired evaluation grid")
    if set(owners) != set(by_token):
        raise ValueError("unmatched sealed forecasts")
    return ids, blocks, angles, tokens, zeros


def _transition(ids, direction, name, metric, flags, angles, tokens, sealed):
    # Evaluation (including oracle) is never an input to either pilot sign.
    counts = {m: {s: prior._counts() for s in prior.SIGNS} for m in METHODS}
    totals = prior._counts()
    for c in ids:
        event = prior._event(flags[c, "nominal"][metric], flags[c, direction][metric])
        totals[event] += 1
        pilot = sealed[tokens[c, PAIRS[name]]][direction]
        oracle = prior.forecast(
            angles[c], *_vector(direction), reverse=name == "reverse"
        )
        for method, sign in (
            ("oracle", oracle),
            ("point", pilot["point"]),
            ("robust", pilot["robust"]),
        ):
            counts[method][sign][event] += 1
    result = {
        "outcome": metric,
        "state": direction,
        "cohorts": len(ids),
        "transitions": totals,
    }
    for method, matrix in counts.items():
        result[method] = {
            "by_sign": matrix,
            "called": len(ids) - sum(matrix["abstain"].values()),
            "correct_gains": matrix["gain"]["gain"],
            "correct_losses": matrix["loss"]["loss"],
            "abstained_gains": matrix["abstain"]["gain"],
            "abstained_losses": matrix["abstain"]["loss"],
        }
    return result


def _verdict(primary):
    counts, robust = primary["transitions"], primary["robust"]
    if min(counts["gain"], counts["loss"]) < MIN_EVENTS:
        return "unevaluable"
    return (
        "supported"
        if 2 * robust["correct_gains"] > counts["gain"]
        and 2 * robust["correct_losses"] > counts["loss"]
        else "not_supported"
    )


def summarize(forecasts, rows, *, cohorts=None):
    """Use ALL registered cohorts, not just calls, successful gates or switchers."""
    expected = None
    if cohorts is not None:
        ci = list(cohorts)
        if (
            not ci
            or any(type(c) is not int or c < 0 for c in ci)
            or len(set(ci)) != len(ci)
        ):
            raise ValueError("distinct nonnegative registered IDs required")
        expected = set(ci)
    sealed = _forecasts(forecasts)
    ids, blocks, angles, tokens, zeros = _grid(rows, expected, sealed)
    flags = {key: prior._flags(block) for key, block in blocks.items()}
    evaluations, unresolved_ids = {}, set()
    zero_reasons, zero_patterns, zero_reasons_all = {}, {}, Counter()
    for st in STATES:
        summary = frontier._cell(60e-6, None, None, [blocks[c, st] for c in ids])
        for k in ("sigma", "amp", "follow"):
            del summary[k]
        evaluations[st] = summary
        reasons, patterns = Counter(), defaultdict(Counter)
        for c in ids:
            reason, pattern = zeros[c, st]
            reasons[reason] += 1
            patterns[reason][pattern] += 1
            if blocks[c, st]["zero"].status == "curvature_unresolved":
                unresolved_ids.add(c)
        zero_reasons[st] = dict(sorted(reasons.items()))
        zero_patterns[st] = {
            k: dict(sorted(v.items())) for k, v in sorted(patterns.items())
        }
        zero_reasons_all.update(reasons)

    contrasts, pilot_calls = {}, {}
    for st in DIRECTIONS:
        for name in PAIRS:
            for key, metric in (
                (st + "_" + name, "joint_" + name),
                (st + "_" + name + "_two", name + "_two"),
            ):
                contrasts[key] = _transition(
                    ids, st, name, metric, flags, angles, tokens, sealed
                )
        for f in FIXTURES:
            subjects = [sealed[tokens[c, f]][st] for c in ids]
            pilot_calls[st + "_" + f] = {
                method: {s: sum(p[method] == s for p in subjects) for s in prior.SIGNS}
                for method in ("robust", "point")
            }
            pilot_calls[st + "_" + f]["robust_abstention_reasons"] = dict(
                sorted(
                    Counter(
                        p["reason"] for p in subjects if p["robust"] == "abstain"
                    ).items()
                )
            )
    primary = contrasts.pop("plus_forward")
    primary["status"] = _verdict(primary)
    return {
        "cohort_count": len(ids),
        "row_count": 12 * len(ids),
        "pilot_subject_count": len(sealed),
        "directional_forecast_count": 2 * len(sealed),
        "primary": primary,
        "secondary": contrasts,
        "evaluation_by_state": evaluations,
        "pilot_calls_by_direction_fixture": pilot_calls,
        "zero": {
            "rows": len(zeros),
            "unresolved_cohort_count": len(unresolved_ids),
            "reasons": dict(sorted(zero_reasons_all.items())),
            "reasons_by_state": zero_reasons,
            "negative_coefficient_patterns_by_state_reason": zero_patterns,
        },
    }
