"""Paired post-seal comparison on the same blind-pilot evaluation and joint rule."""

from p4_blind_forecast import analysis as blind


METHODS = ("legacy", "projected")
SIGNS = blind.prior.SIGNS
EVENTS = blind.prior.EVENTS


def _view(records, method):
    # Do not expose the evaluation, the other forecast, or the pilot inputs as
    # predictors. The frozen scorer consumes labels already in the sealed table.
    out = []
    for r in records:
        if not isinstance(r.get(method), dict) or set(r[method]) != set(
            blind.DIRECTIONS
        ):
            raise ValueError(f"both signed {method} forecasts required")
        out.append({"token": r["token"], **r[method]})
    return out


def _paired(views, rows, ids, primaries):
    sealed = {m: blind._forecasts(v) for m, v in views.items()}
    _, blocks, _, tokens, _ = blind._grid(rows, set(ids), sealed["legacy"])
    cells = {e: {old: dict.fromkeys(SIGNS, 0) for old in SIGNS} for e in EVENTS}
    for c in ids:
        event = blind.prior._event(
            blind.prior._flags(blocks[c, "nominal"])["joint_forward"],
            blind.prior._flags(blocks[c, "plus"])["joint_forward"],
        )
        subject = tokens[c, blind.PAIRS["forward"]]
        old, new = (sealed[m][subject]["plus"]["robust"] for m in METHODS)
        cells[event][old][new] += 1

    # Explicitly check that the paired inventory marginalizes to each separate
    # frozen-method analysis, including non-switches and abstentions.
    for e, matrix in cells.items():
        for s in SIGNS:
            if (
                sum(matrix[s].values())
                != primaries["legacy"]["robust"]["by_sign"][s][e]
                or sum(row[s] for row in matrix.values())
                != primaries["projected"]["robust"]["by_sign"][s][e]
            ):
                raise ValueError("paired counts disagree with method marginals")

    switches = {}
    wrong = dict.fromkeys(METHODS, 0)
    for event, opposite in (("gain", "loss"), ("loss", "gain")):
        m = cells[event]
        switches[event] = {
            "newly_correct": sum(m[o][event] for o in SIGNS if o != event),
            "lost_correct": sum(m[event][n] for n in SIGNS if n != event),
            "newly_wrong": sum(m[o][opposite] for o in SIGNS if o != opposite),
            "removed_wrong": sum(m[opposite][n] for n in SIGNS if n != opposite),
        }
        wrong["legacy"] += sum(m[opposite].values())
        wrong["projected"] += sum(row[opposite] for row in m.values())

    totals = primaries["legacy"]["transitions"]
    loss = {m: p["robust"]["correct_losses"] for m, p in primaries.items()}
    if min(totals["loss"], totals["gain"]) < blind.MIN_EVENTS:
        verdict = "unevaluable"
    elif loss["projected"] > loss["legacy"] and wrong["projected"] <= wrong["legacy"]:
        verdict = "supported"
    else:
        verdict = "not_supported"
    return {
        "by_event_legacy_projected": cells,
        "switches": switches,
        "wrong_direction_calls": wrong,
        "any_projected_correct_loss": loss["projected"] > 0,
        "comparative_status": verdict,
    }


def summarize(forecasts, rows, *, cohorts):
    """Assess two absolute gates and the distinct registered comparative gate."""
    records, rows, ids = list(forecasts), list(rows), tuple(cohorts)
    views = {m: _view(records, m) for m in METHODS}
    results = {m: blind.summarize(v, rows, cohorts=ids) for m, v in views.items()}
    old = results["legacy"]
    primaries = {m: r["primary"] for m, r in results.items()}
    return {
        "cohort_count": old["cohort_count"],
        "row_count": old["row_count"],
        "pilot_subject_count": old["pilot_subject_count"],
        "directional_forecast_count": len(METHODS) * old["directional_forecast_count"],
        "primary": {
            "transitions": primaries["legacy"]["transitions"],
            **primaries,
            "paired": _paired(views, rows, ids, primaries),
        },
        "secondary": {m: r["secondary"] for m, r in results.items()},
        "pilot_calls_by_method": {
            m: r["pilot_calls_by_direction_fixture"] for m, r in results.items()
        },
        "evaluation_by_state": old["evaluation_by_state"],
        "zero": old["zero"],
    }
