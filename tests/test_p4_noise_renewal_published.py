"""Independent archive checks. No measurement or registered random draws."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from math import cos, isclose, pi, sin
from pathlib import Path
import sys

import pytest
from scipy.stats import binom, binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_audits import endpoint_coupling as coupling  # noqa: E402
from p4_noise_renewal import panel  # noqa: E402

BASE = ROOT / "docs/data/p4_noise_renewal"
PILOT = BASE / "pilot"
EVAL = BASE / "evaluation"
ONE = "one_not_excluded"
TWO = "two_required_in_family"
ZERO = "zero_not_excluded"


def _history(p, side):
    radii = [0, 3, 6, 9, 12, 18, 24, 36]
    states = []
    for r, h in zip(radii, p["history"], strict=True):
        assert r == h["micro"]
        v = h["states"][side]
        assert v["external_ok"] and v["site_ok"]
        assert v["single"] == (TWO if v["lower"] > 0 else ONE)
        states.append(v)
    first = next(
        (r for r, v in zip(radii, states, strict=True) if v["lower"] > 0), None
    )
    zero = states[-1]["zero"]
    assert zero != "common_mode_unidentified"
    group = "retained" if zero == ZERO else "failed"
    assert p["groups"][side] == {
        "first_split": first,
        "history": "at_risk" if first is None else "split",
        "incomplete": False,
        "group": group,
    }
    b = (1 if side == "plus" else -1) * 125e-6 * complex(cos(pi / 7), sin(pi / 7))
    m = p["pilot"]["measured"]
    warning = m["status"] != ZERO or abs(complex(*m["c"]) - b) > m["rc"]
    label = "warn" if warning else "survive"
    assert p["pilot"][side]["label"] == label
    return first, group, label


def _block(e, arm, side):
    rows = {v["fixture"]: v for v in e["arms"][arm]["rows"] if v["state"] == side}
    assert set(rows) == {"double", "zero", "pair-d160", "reverse-d160"}
    assert all(v["external_ok"] and v["site_ok"] for v in rows.values())
    assert rows["zero"]["status"] != "common_mode_unidentified"
    for f in ("double", "pair-d160", "reverse-d160"):
        v = rows[f]
        assert v["status"] == (TWO if v["lower"] > 0 else ONE)
        truth = 0 if f == "double" else 0.16
        assert v["separation_covered"] == (v["lower"] <= truth <= v["upper"])
    return rows


def _covered(row):
    return row["center_covered"] and row["separation_covered"]


def _count(p, e, side, tally):
    first, g, warning = _history(p, side)
    if first is not None:
        tally["earlier", str(first)] += 1
        return
    tally["risk"] += 1
    tally[g] += 1
    outcomes = []
    half = int(p["cohort"] >= 26148)
    for arm in ("shared", "fresh"):
        rows = _block(e, arm, side)
        split = rows["double"]["lower"] > 0
        live = rows["zero"]["status"] == ZERO
        event = "split" if split else "one"
        outcomes.append(event)
        tally[g, arm, event] += 1
        tally[half, g, arm, event] += 1
        tally[arm, "by_pilot", warning, event] += 1
        tally[arm, "by_live_zero", "retained" if live else "failed", event] += 1
        if arm == "shared":
            continue
        kept = g == "retained" and live
        tally["kept"] += kept
        tally["split"] += kept and split
        tally["interval_failure"] += kept and any(
            not _covered(v) for f, v in rows.items() if f != "zero"
        )
        for key, f in (("forward", "pair-d160"), ("reverse", "reverse-d160")):
            two = rows[f]["lower"] > 0
            tally[key] += kept and two
            tally["excluded", key] += not kept and two
            tally["joint", key] += (
                kept
                and two
                and not split
                and _covered(rows["double"])
                and _covered(rows[f])
            )
    tally["transition", g, *outcomes] += 1


def recount():
    counts = {s: Counter() for s in ("plus", "minus")}
    with (
        gzip.open(PILOT / "forecasts.jsonl.gz", "rt") as src,
        gzip.open(EVAL / "cohorts.jsonl.gz", "rt") as dst,
    ):
        for c, p, e in zip(
            range(24100, 28196), map(json.loads, src), map(json.loads, dst), strict=True
        ):
            assert c == p["cohort"] == e["cohort"]
            assert p["noise"] == e["arms"]["shared"]["noise"]
            assert (
                len(
                    set(p["noise"].values())
                    | set(p["blank_noise"].values())
                    | set(e["arms"]["fresh"]["noise"].values())
                )
                == 15
            )
            assert (
                abs(
                    complex(*p["history"][-1]["offset"]) * 4 / 3 - complex(*e["offset"])
                )
                < 1e-18
            )
            for side, tally in counts.items():
                _count(p, e, side, tally)
    return counts


def _verify_bound(check, k, n, upper):
    assert (check["events"], check["denominator"]) == (k, n)
    assert check["bound"] == ("upper" if upper else "lower")
    assert check["rate"] == k / n
    for field, tail in (("one_sided_95", 0.05), ("simultaneous", 0.05 / 12)):
        limit = check[field]
        if upper and k == n:
            assert limit == 1
        elif not upper and k == 0:
            assert limit == 0
        else:
            # Independently test the defining binomial tail. Limits rounded at 1e-10.
            prob = binom.cdf(k, n, limit) if upper else binom.sf(k - 1, n, limit)
            assert isclose(prob, tail, abs_tol=2e-8)
    cutoff = 0.01 if upper else 0.50
    assert check["target"] == cutoff
    tail_at_cutoff = binom.cdf(k, n, cutoff) if upper else binom.sf(k - 1, n, cutoff)
    assert check["passed"] is bool(tail_at_cutoff <= 0.05 / 12)


def _verify_envelope(report, t):
    env = report["envelope"]
    _verify_bound(
        env["prior_split"], t["retained", "fresh", "split"], t["retained"], True
    )
    assert env["excluded"] == t["risk"] - t["kept"]
    for k, check in env["live_checks"].items():
        _verify_bound(
            check,
            t[k],
            t["risk"] if k == "kept" else t["kept"],
            k in ("split", "interval_failure"),
        )
    for key in ("forward", "reverse"):
        assert env["two_outside"][key] == t["excluded", key]
        assert report["kept_fresh"]["joint_" + key] == t["joint", key]
        assert report["joint_per_at_risk"][key] == t["joint", key] / t["risk"]


def test_independent_recount():
    summary = json.loads((EVAL / "summary.json").read_bytes())
    counts = recount()
    for side, t in counts.items():
        s = summary["risk_by_side"][side]
        a = s["primary"]
        assert s["prefix"] == {"at_risk": t["risk"], "split": 4096 - t["risk"]}
        assert s["first_split_through_36"] == {
            str(r): t["earlier", str(r)]
            for r in (0, 3, 6, 9, 12, 18, 24, 36)
            if t["earlier", str(r)]
        }
        for g, matrix in a["shared_by_fresh"].items():
            for from_, row in matrix.items():
                for to, n in row.items():
                    assert n == t["transition", g, from_, to]
        diffs = []
        for arm, overlaps in s["at_risk_overlaps"].items():
            for key, groups in overlaps.items():
                for label, events in groups.items():
                    for event, n in events.items():
                        assert n == t[arm, key, label, event]
            for g in ("failed", "retained"):
                stats = a["groups"][g][arm]
                assert (stats["n"], stats["split"], stats["unknown"]) == (
                    t[g],
                    t[g, arm, "split"],
                    0,
                )
                for i, h in enumerate(s["halves"]):
                    for event in ("split", "one"):
                        assert h["groups"][g][arm][event] == t[i, g, arm, event]
            diff = (
                t["failed", arm, "split"] / t["failed"]
                - t["retained", arm, "split"] / t["retained"]
            )
            diffs.append((arm, diff))
            assert a["gaps"][arm]["difference"] == diff
            # Independent exact inversion (root solver in scipy.stats).
            low, high = [
                binomtest(t[g, arm, "split"], t[g], alternative=alt).proportion_ci(
                    confidence_level=1 - 0.05 / 4
                )[idx]
                for g, alt, idx in (("failed", "greater", 0), ("retained", "less", 1))
            ]
            assert isclose(
                a["gaps"][arm]["simultaneous_lower"], low - high, abs_tol=1e-9
            )
        assert a["fresh_minus_shared"] == dict(diffs)["fresh"] - dict(diffs)["shared"]
        _verify_envelope(s, t)


def test_published_receipts_and_retally():
    h = json.loads((BASE / "history.json").read_bytes())
    seal = "001520492aa30daa7e998923a47913b0ec990b4e6d275fbd70ad45fef8470b80"
    manifest = "c913776a5cacbe97ac4026e7e781072563c8fd75a329d37093ae3e6cb9f532d7"
    assert (
        h["pilot_seal_sha256"]
        == seal
        == sha256((PILOT / "seal.json").read_bytes()).hexdigest()
    )
    assert h["evaluation_manifest_sha256"] == manifest
    s = panel.retally(PILOT, seal, EVAL, manifest)
    assert s["cohorts"] == 4096 and s["scientific_authority"] is False
    assert s["primary"] == "persists"
    assert s["reliability"] == {"live_status": "met", "prior_status": "not_met"}
    for side, gold in (
        ("plus", (1328, 378, 403, 2401, 2, 28, 2103, 1212, 1212)),
        ("minus", (1391, 366, 371, 2338, 2, 47, 2044, 1191, 1206)),
    ):
        report = s["risk_by_side"][side]
        f, r = (report["primary"]["groups"][k] for k in ("failed", "retained"))
        checks = report["envelope"]["live_checks"]
        assert (
            f["fresh"]["n"],
            f["shared"]["split"],
            f["fresh"]["split"],
            r["fresh"]["n"],
            r["shared"]["split"],
            r["fresh"]["split"],
            checks["kept"]["events"],
            checks["forward"]["events"],
            checks["reverse"]["events"],
        ) == gold
        assert checks["interval_failure"]["events"] == checks["split"]["events"] == 0
        assert all(x["passed"] for x in checks.values())
        assert not report["envelope"]["prior_split"]["passed"]


@pytest.fixture(scope="module")
def diagnostic():
    return coupling.audit()


def test_exploratory_blank_swap_is_not_an_acquisition(diagnostic):
    counts = diagnostic["swap"]
    for key, expected in {
        "plus/fresh/prior_retained": (2401, 2103, 2202, 11),
        "minus/fresh/prior_retained": (2338, 2044, 2157, 16),
        "plus/fresh/all": (4096, 2207, 2203, 11),
        "minus/fresh/all": (4096, 2158, 2158, 16),
        "plus/shared/all": (4096, 2203, 2207, 15),
        "minus/shared/all": (4096, 2158, 2158, 12),
    }.items():
        same, cross = (counts[key][label] for label in ("same", "cross"))
        assert same["base"] == cross["base"]
        assert same["split"] == same["interval_failure"] == 0
        assert cross["split"] == cross["interval_failure"]
        assert (same["base"], same["kept"], cross["kept"], cross["split"]) == expected
    for side, n, f, r in (("plus", 98, 61, 56), ("minus", 109, 59, 64)):
        extra = counts[f"{side}/fresh/prior_failed"]["same"]
        assert extra["interval_failure"] == extra["split"] == 0
        assert (extra["kept"], extra["forward_two"], extra["reverse_two"]) == (n, f, r)


def test_exploratory_support_and_control_only_availability(diagnostic):
    result = diagnostic
    for side, risk, kept, split in (
        (
            "plus",
            (487, 546, 625, 686, 679, 706),
            (0, 1, 111, 606, 679, 706),
            (219, 158, 51, 3, 0, 0),
        ),
        (
            "minus",
            (485, 559, 662, 658, 664, 701),
            (0, 1, 93, 585, 664, 701),
            (222, 138, 56, 2, 0, 0),
        ),
    ):
        bands = [result["angle_lower_deg"][side][str(i)] for i in range(0, 180, 30)]
        assert sum(b["all"] for b in bands) == 4096
        for field, expected in (("risk", risk), ("kept", kept), ("new_split", split)):
            assert tuple(b[field] for b in bands) == expected
    # Independent inventory from the two blank observations alone, including
    # paths previously split. No history category or geometric input.
    flags = Counter()
    with (
        gzip.open(PILOT / "forecasts.jsonl.gz", "rt") as src,
        gzip.open(EVAL / "cohorts.jsonl.gz", "rt") as dst,
    ):
        for p, e in zip(map(json.loads, src), map(json.loads, dst), strict=True):
            assert p["cohort"] == e["cohort"]
            signs = []
            for side in ("plus", "minus"):
                first = p["history"][-1]["states"][side]
                rows = _block(e, "fresh", side)
                margins = rows["zero"]["zero_diagnostic"]["coefficient_margins"]
                assert first["external_ok"] and first["site_ok"]
                assert (min(margins) >= 0) == (rows["zero"]["status"] == ZERO)
                if first["zero"] == ZERO and min(margins) >= 0:
                    signs.append(side)
            flags[tuple(signs)] += 1
    assert flags == {(): 82, ("plus",): 1970, ("minus",): 1910, ("plus", "minus"): 134}
    a = result["available_signs"]
    for key, expected in {
        "plus": (0, 0, 40, 546, 678, 706),
        "minus": (701, 663, 514, 32, 0, 0),
        "both": (0, 1, 71, 61, 1, 0),
        "neither": (0, 0, 34, 48, 0, 0),
    }.items():
        assert (
            tuple(a[key][f"plus_angle_from_{i}"] for i in range(0, 180, 30)) == expected
        )
    for label, n in (("neither", 82), ("plus", 1970), ("minus", 1910), ("both", 134)):
        assert a[label]["n"] == n
        if label != "neither":
            assert a[label]["any_interval_failure"] == a[label]["any_split"] == 0
    for k, plus, minus, both, either in (
        ("forward_two", 1126, 1110, 35, 132),
        ("reverse_two", 1129, 1130, 25, 134),
    ):
        assert a["plus"][k + "_all"] == a["plus"][k + "_any"] == plus
        assert a["minus"][k + "_all"] == a["minus"][k + "_any"] == minus
        assert a["both"][k + "_all"] == both
        assert a["both"][k + "_any"] == either


def test_exploratory_resolution_does_not_confuse_coverage_with_precision(diagnostic):
    for side, n, expected in (
        ("plus", 2103, ((1212, 978, 0.1527436), (1212, 959, 0.1537439))),
        ("minus", 2044, ((1191, 927, 0.1532068), (1206, 955, 0.1534037))),
    ):
        observed = diagnostic["fresh_live_resolution"][side]
        single = observed["double"]
        assert single["two_required"] == {"n": 0}
        assert single["kept"]["n"] == single["kept"]["contains"]["0.0"] == n
        assert single["kept"]["contains"]["0.16"] == n
        assert single["kept"]["minimum_upper"] > 0.16
        for fixture, (two, inside, width) in zip(
            ("pair-d160", "reverse-d160"), expected, strict=True
        ):
            assert observed[fixture]["kept"]["n"] == n
            hit = observed[fixture]["two_required"]
            assert hit["n"] == two
            assert hit["contains"] == {
                "0.0": 0,
                "0.12": inside,
                "0.16": two,
                "0.2": two,
            }
            assert isclose(hit["width_median"], width, abs_tol=5e-8)
