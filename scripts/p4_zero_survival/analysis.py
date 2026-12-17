"""Post-seal paired counts. Screened calls can only move to abstention."""

from collections import Counter, defaultdict

from p4_blind_forecast import analysis as prior
from p4_transfer_frontier import analysis as reader
from . import forecast

POLICIES = ("base", "screened")
EVENTS = prior.prior.EVENTS
SIGNS = prior.prior.SIGNS
ACTUAL = ("retained", "failed", "unavailable")


def _view(records, policy):
    # These views read the already sealed labels; neither predictor is called.
    view = []
    for record in records:
        row = {"token": record["token"]}
        for side in forecast.SIDES:
            entry = record[side]
            base = entry["base"]
            sign = base["robust"] if policy == "base" else entry["screened"]
            row[side] = {
                "point": base["point"],
                "robust": sign,
                "reason": base["reason"] if sign == base["robust"] else "zero-screen",
            }
        view.append(row)
    return view


def _zero_outcome(before, after):
    if any(
        z.status in (reader.EXTERNAL_VETO, reader.SITE_VETO, "common_mode_unidentified")
        for z in (before, after)
    ):
        return "unavailable"
    return "retained" if before.status == after.status == reader.ZERO else "failed"


def _zero_table(observations):
    matrix = {label: dict.fromkeys(ACTUAL, 0) for label in forecast.ZERO_LABELS}
    for label, observed in observations:
        matrix[label][observed] += 1
    n = sum(sum(row.values()) for row in matrix.values())
    warned = sum(matrix["warn"].values())
    failures = sum(row["failed"] for row in matrix.values())
    return {
        "cohorts": n,
        "forecast_by_outcome": matrix,
        "warned": warned,
        "observed_failures": failures,
        "uniform_expected_warning_hits": warned * failures / n,
    }


def _loss_mode(after):
    pair, one, zero = (after[k] for k in ("pair-d160", "double", "zero"))
    if not pair.external_ok or not pair.site_ok:
        return "veto"
    failed = []
    if pair.status != reader.TWO:
        failed.append("pair")
    if one.status != reader.ONE:
        failed.append("single")
    if zero.status != reader.ZERO:
        failed.append("zero")
    if any(o.center is False or o.separation is False for o in (pair, one)):
        failed.append("coverage")
    if not failed:
        raise ValueError("loss has no failed requirement")
    return "+".join(failed)


def tradeoff(pairs):
    """Each tuple is (joint event, base sign, screened sign, loss mode or None)."""
    by_event = {e: {s: dict.fromkeys(SIGNS, 0) for s in SIGNS} for e in EVENTS}
    modes = defaultdict(lambda: {s: dict.fromkeys(SIGNS, 0) for s in SIGNS})
    counts = dict.fromkeys(EVENTS, 0)
    total = Counter()
    withheld = Counter()
    for event, old, new, mode in pairs:
        if new not in ("abstain", old):
            raise ValueError("screen cannot reverse or add a sign")
        if bool(mode) != (event == "loss"):
            raise ValueError("loss mode inconsistent with actual event")
        counts[event] += 1
        by_event[event][old][new] += 1
        if mode:
            modes[mode][old][new] += 1
        if old == "abstain":
            continue
        if event in ("both", "neither"):
            key = event
        else:
            key = ("correct_" if old == event else "wrong_on_") + event
        total[key] += 1
        if new == "abstain":
            withheld[key] += 1
    keys = (
        "correct_gain",
        "correct_loss",
        "wrong_on_gain",
        "wrong_on_loss",
        "both",
        "neither",
    )
    called, held = sum(total.values()), sum(withheld.values())
    wrong = total["wrong_on_gain"] + total["wrong_on_loss"]
    saved = withheld["wrong_on_gain"] + withheld["wrong_on_loss"]
    lost = withheld["correct_gain"] + withheld["correct_loss"]
    if min(counts["gain"], counts["loss"]) < prior.MIN_EVENTS or not wrong:
        verdict = "unevaluable"
    else:
        verdict = "supported" if saved > 0 and lost == 0 else "not_supported"
    return {
        "status": verdict,
        "events": counts,
        "base_called": called,
        "new_abstentions": held,
        "wrong_before": wrong,
        "wrong_after": wrong - saved,
        "wrong_prevented": saved,
        "correct_forfeited": lost,
        "withheld_breakdown": {k: withheld[k] for k in keys},
        "uniform_expected_withheld": {
            k: held * total[k] / called if called else None for k in keys
        },
        "by_event_base_screened": by_event,
        "loss_modes_base_screened": dict(modes),
    }


def summarize(table, rows, *, cohorts):
    ids = tuple(cohorts)
    controls = {r["key"]: r["control"] for r in table}
    if len(controls) != len(ids) or len(controls) != len(table):
        raise ValueError("missing or duplicate control")
    subjects = [r for group in table for r in group["subjects"]]
    views = {m: _view(subjects, m) for m in POLICIES}
    scores = {m: prior.summarize(v, rows, cohorts=ids) for m, v in views.items()}
    sealed = {m: prior._forecasts(v) for m, v in views.items()}
    _, blocks, _, tokens, _ = prior._grid(rows, set(ids), sealed["base"])
    z = {side: [] for side in forecast.SIDES}
    pairs = []
    for c in ids:
        control = controls[tokens[c, "zero"]]
        before = blocks[c, "nominal"]
        for side in forecast.SIDES:
            z[side].append(
                (
                    control[side]["label"],
                    _zero_outcome(before["zero"], blocks[c, side]["zero"]),
                )
            )
        after = blocks[c, "plus"]
        event = prior.prior._event(
            prior.prior._flags(before)["joint_forward"],
            prior.prior._flags(after)["joint_forward"],
        )
        token = tokens[c, "pair-d160"]
        old, new = (sealed[m][token]["plus"]["robust"] for m in POLICIES)
        pairs.append((event, old, new, _loss_mode(after) if event == "loss" else None))
    comparison = tradeoff(pairs)
    for policy in POLICIES:
        p = scores[policy]["primary"]
        if p["transitions"] != comparison["events"]:
            raise ValueError("joint denominators differ")
        for event, matrix in comparison["by_event_base_screened"].items():
            for sign in SIGNS:
                n = (
                    sum(matrix[sign].values())
                    if policy == "base"
                    else sum(r[sign] for r in matrix.values())
                )
                if n != p["robust"]["by_sign"][sign][event]:
                    raise ValueError("paired matrix disagrees with arm tally")
    base = scores["base"]
    return {
        "cohorts": len(ids),
        "evaluation_rows": len(rows),
        "signed_subjects_per_policy": 2 * len(subjects),
        "signed_zeros": 2 * len(ids),
        "primary": comparison,
        "zero_prediction": {side: _zero_table(obs) for side, obs in z.items()},
        "absolute": {m: r["primary"] for m, r in scores.items()},
        "secondary": {m: r["secondary"] for m, r in scores.items()},
        "pilot_calls": {
            m: r["pilot_calls_by_direction_fixture"] for m, r in scores.items()
        },
        "evaluation_by_state": base["evaluation_by_state"],
        "zero_diagnostics": base["zero"],
    }
