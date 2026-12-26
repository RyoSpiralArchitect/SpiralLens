"""Post-seal crossover scoring. Only whole cohorts contribute independent signs."""

from collections import Counter
from math import comb

from p4_blind_forecast import analysis as blind
from p4_zero_survival import analysis as screen

from .acquire import RADII, SIDES, SLOTS

PAIRINGS = ("persistent", "redrawn")
CUTOFF = 0.05 / (len(RADII) - 1)


def _counts(deltas):
    counts = Counter(deltas)
    if not counts or counts.keys() - {-1, 0, 1}:
        raise ValueError("expected one signed comparison per cohort")
    return {"wins": counts[1], "ties": counts[0], "losses": counts[-1]}


def _tail(n, k):
    return sum(comb(n, j) for j in range(k, n + 1)) / (1 << n)


def _hits(pairs):
    table = screen._zero_table(pairs)
    matrix = table["forecast_by_outcome"]
    hits = matrix["warn"]["failed"]
    w, f = table["warned"], table["observed_failures"]
    return {
        "table": matrix,
        "warned": w,
        "failures": f,
        "hits": hits,
        "hits_per_warning": hits / w if w else None,
        "hits_per_failure": hits / f if f else None,
    }


def zero_contrast(observations):
    """Each input row contains two (sealed label, observed outcome) tuples."""
    matched, crossed, deltas = [], [], []
    unavailable = 0
    for (w0, f0), (w1, f1) in observations:
        matched.extend(((w0, f0), (w1, f1)))
        crossed.extend(((w1, f0), (w0, f1)))
        unavailable += "unavailable" in (w0, f0, w1, f1)
        deltas.append(
            ((w0 == "warn") - (w1 == "warn")) * ((f0 == "failed") - (f1 == "failed"))
        )
    a, b = _hits(matched), _hits(crossed)
    if a["hits"] - b["hits"] != sum(deltas):
        raise ValueError("unpaired hit excess")
    counts = _counts(deltas)
    wins, losses = counts["wins"], counts["losses"]
    n = wins + losses
    return {
        "cohorts": len(deltas),
        "opportunities": len(matched),
        "unavailable_cohorts": unavailable,
        "persistent": a,
        "redrawn": b,
        **counts,
        "extra_hits": sum(deltas),
        "extra_per_opportunity": sum(deltas) / len(matched),
        "upper_tail": _tail(n, wins) if not unavailable else None,
        "two_sided": min(1.0, 2 * _tail(n, max(wins, losses)))
        if not unavailable
        else None,
    }


def boundary(contrasts):
    if set(contrasts) != set(RADII):
        raise ValueError("incomplete persistence grid")
    placebo = contrasts[0]["two_sided"]
    passing = [
        r
        for r in RADII[1:]
        if contrasts[r]["upper_tail"] is not None
        and contrasts[r]["upper_tail"] <= CUTOFF
        and contrasts[r]["extra_hits"] > 0
    ]
    first = None
    if placebo is None or placebo <= 0.05:
        status = "unevaluable"
    else:
        for r in reversed(RADII[1:]):
            if r not in passing:
                break
            first = r
        status = "detected" if first is not None else "no_sustained_advantage"
    return {
        "status": status,
        "placebo_two_sided": placebo,
        "per_radius_cutoff": CUTOFF,
        "passing_micro": passing,
        "sustained_from_micro": first,
    }


def _view(subject, index, slot, blank):
    row = {"token": f"{slot}:{subject['token']}"}
    for s in SIDES:
        base = subject[s]
        sign = base["robust"] if blank is None else blank["screened"][s][index]
        row[s] = {
            "point": base["point"],
            "robust": sign,
            "reason": base["reason"] if sign == base["robust"] else "zero-screen",
        }
    return row


def _costs(pairs):
    results = {p: screen.tradeoff(records) for p, records in pairs.items()}
    a, b = (results[k] for k in PAIRINGS)
    if any(
        a[k] != b[k]
        for k in ("events", "base_called", "new_abstentions", "wrong_before")
    ):
        raise ValueError("crossover changed the withholding budget or evaluation")

    def effects(rows, correct):
        # Unchanged cases and already absent signs never count as saves.
        held = [
            int(event in ("gain", "loss") and old != new and (old == event) == correct)
            for event, old, new, _ in rows
        ]
        return [x + y for x, y in zip(held[::2], held[1::2], strict=True)]

    for correct, name in (
        (False, "extra_wrong_prevented"),
        (True, "extra_correct_preserved"),
    ):
        left, right = (effects(pairs[p], correct) for p in PAIRINGS)
        results[name] = _counts(
            [(y - x if correct else x - y) for x, y in zip(left, right, strict=True)]
        )
    return results


def _level(groups, ids, blocks, radius_index):
    # Distinct temporary row keys for the two measured slots permit reuse of
    # the registered joint scorer. Restore cohort pairs before any comparison.
    rows, controls = [], {}
    views = {p: [] for p in ("base", *PAIRINGS)}
    for c, group in zip(ids, groups, strict=True):
        blanks = [group["blanks"][j * len(RADII) + radius_index] for j in SLOTS]
        for j in SLOTS:
            key = 2 * c + j
            controls[key] = blanks[j]["blank"]
            for row in blocks[key]:
                rows.append({**row, "cohort": key, "token": f"{j}:{row['token']}"})
            for i, subject in enumerate(group["subjects"]):
                views["base"].append(_view(subject, i, j, None))
                views["persistent"].append(_view(subject, i, j, blanks[j]))
                views["redrawn"].append(_view(subject, i, j, blanks[1 - j]))

    scores = {p: blind.summarize(v, rows, cohorts=controls) for p, v in views.items()}
    forecasts = {p: blind._forecasts(v) for p, v in views.items()}
    _, grid, _, tokens, _ = blind._grid(rows, set(controls), forecasts["base"])
    observations = {side: [] for side in SIDES}
    pairs = {p: [] for p in PAIRINGS}
    for c in ids:
        for side in SIDES:
            observations[side].append(
                [
                    (
                        controls[k][side]["label"],
                        screen._zero_outcome(
                            grid[k, "nominal"]["zero"], grid[k, side]["zero"]
                        ),
                    )
                    for k in (2 * c, 2 * c + 1)
                ]
            )
        for k in (2 * c, 2 * c + 1):
            before, after = grid[k, "nominal"], grid[k, "plus"]
            event = blind.prior._event(
                blind.prior._flags(before)["joint_forward"],
                blind.prior._flags(after)["joint_forward"],
            )
            token = tokens[k, "pair-d160"]
            old = forecasts["base"][token]["plus"]["robust"]
            mode = screen._loss_mode(after) if event == "loss" else None
            for p in PAIRINGS:
                pairs[p].append(
                    (event, old, forecasts[p][token]["plus"]["robust"], mode)
                )
    costs = _costs(pairs)
    for p in PAIRINGS:
        if costs[p]["events"] != scores[p]["primary"]["transitions"]:
            raise ValueError("switch denominators disagree")

    half = len(ids) // 2
    obs = observations["plus"]
    base = scores["base"]
    # The parent was called with a temporary ID per (cohort,slot). Never label
    # those nested rows as independent cohorts in the published diagnostics.
    for s in scores.values():
        for detail in (
            s["primary"],
            *s["secondary"].values(),
            *s["evaluation_by_state"].values(),
        ):
            detail["opportunities"] = detail.pop("cohorts")
    base["zero"]["unresolved_opportunities"] = base["zero"].pop(
        "unresolved_cohort_count"
    )
    return {
        "micro": RADII[radius_index],
        "plus": zero_contrast(obs),
        "minus": zero_contrast(observations["minus"]),
        "plus_halves": [zero_contrast(obs[:half]), zero_contrast(obs[half:])],
        "costs": costs,
        "absolute": {p: s["primary"] for p, s in scores.items()},
        "secondary": {p: s["secondary"] for p, s in scores.items()},
        "evaluation_by_state": base["evaluation_by_state"],
        "zero_diagnostics": base["zero"],
    }


def summarize(groups, ids, levels):
    reports = [_level(groups, ids, levels[r], i) for i, r in enumerate(RADII)]
    return {
        "cohorts": len(ids),
        "slots": len(SLOTS),
        "levels": reports,
        "opportunities_per_level": 2 * len(ids),
        "primary": boundary({r["micro"]: r["plus"] for r in reports}),
        "scientific_authority": False,
    }
