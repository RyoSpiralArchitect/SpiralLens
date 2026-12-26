"""Independent archive recount. No reader imports on the manual scoring path."""

from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from math import acos, cos, degrees, pi, sin
from pathlib import Path
import sys

import pytest
from scipy.stats import binom, binomtest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/data/p4_blank_factorial"
P, E = BASE / "pilot", BASE / "evaluation"
N = 8192
ARMS = ("SS", "IS", "SI", "II")
SIGNS = ("plus", "minus")
FIX = ("double", "pair-d160", "reverse-d160")
ONE, TWO, ZERO = "one_not_excluded", "two_required_in_family", "zero_not_excluded"


def _manual_target(block):
    assert set(block) == set(FIX)
    observed = []
    for f in FIX:
        r = block[f]
        assert r["external_ok"] and r["site_ok"]
        assert r["status"] == (ONE if r["lower"] == 0 else TWO)
        truth = 0 if f == "double" else 0.16
        assert r["separation_covered"] is (r["lower"] <= truth <= r["upper"])
        assert type(r["center_covered"]) is bool
        observed.append(
            (r["lower"] > 0, r["center_covered"] and r["separation_covered"])
        )
    (split, covered), (forward, ok_f), (reverse, ok_r) = observed
    return {
        "split": split,
        "interval_failure": not (covered and ok_f and ok_r),
        "forward": forward,
        "reverse": reverse,
        "joint_forward": not split and covered and forward and ok_f,
        "joint_reverse": not split and covered and reverse and ok_r,
    }


def _add(t, outcome):
    t["kept"] += 1
    t.update(outcome)


def _direction(offset):
    x, y = offset
    return min(
        int(
            degrees(acos(max(-1, min(1, (x * cos(pi / 7) + y * sin(pi / 7)) / 48e-6))))
            // 30
        ),
        5,
    )


def _check_counts(saved, manual):
    for k in (
        "kept",
        "split",
        "interval_failure",
        "forward",
        "reverse",
        "joint_forward",
        "joint_reverse",
    ):
        assert saved[k] == manual[k], k


def _check_limit(limit, k, n):
    assert (k, n) == (limit["events"], limit["n"])
    upper = limit["direction"] == "upper"
    for level, tail in (("ordinary", 0.05), ("simultaneous", 0.025 / 40)):
        x = limit[level]
        assert (
            binom.cdf(k, n, x) if upper else binom.sf(k - 1, n, x)
        ) == pytest.approx(tail, abs=2e-7)
    target = 0.01 if upper else 0.50
    tail_at_target = binom.cdf(k, n, target) if upper else binom.sf(k - 1, n, target)
    assert limit["passed"] is bool(tail_at_target <= 0.025 / 40)


def test_independent_recount():
    summary = json.loads((E / "summary.json").read_bytes())
    tabs = defaultdict(Counter)
    streams = set()
    with (
        gzip.open(P / "forecasts.jsonl.gz") as pilot,
        gzip.open(E / "cohorts.jsonl.gz") as target,
    ):
        for i, a, b in zip(range(N), pilot, target, strict=True):
            p, e = json.loads(a), json.loads(b)
            assert p["cohort"] == e["cohort"] == 30100 + i
            assert p["offset"] == e["offset"]
            ar = p["blanks"]
            main = e["noise"]
            independent = ar["II"]["noise"]
            h = {v for d in (p["noise"], main, independent) for v in d.values()}
            assert len(h) == 15 and not streams.intersection(h)
            streams.update(h)
            band = _direction(p["offset"])
            for k in ARMS:
                on = main if k in ("SS", "SI") else independent
                bg = main if k in ("SS", "IS") else independent
                assert ar[k]["noise"] == dict(bg, on=on["on"])
            result = {}
            votes = {k: [] for k in ARMS}
            for s in SIGNS:
                t = {r["fixture"]: r for r in e["rows"] if r["state"] == s}
                out = _manual_target(t)
                result[s] = out
                z = {k: next(r for r in ar[k]["rows"] if r["state"] == s) for k in ARMS}
                assert all(v["external_ok"] and v["site_ok"] for v in z.values())
                for field in ("background_hashes", "off_hash"):
                    assert t["double"][field] == z["SS"][field] == z["IS"][field]
                    assert z["SI"][field] == z["II"][field] != z["SS"][field]
                assert z["SS"]["on_hash"] == z["SI"]["on_hash"]
                assert z["IS"]["on_hash"] == z["II"]["on_hash"] != z["SS"]["on_hash"]
                history = [q["states"][s] for q in p["history"]]
                assert len(history) == 8 and all(
                    q["single"] in (ONE, TWO) for q in history
                )
                at_risk = all(q["lower"] == 0 for q in history)
                prior = history[-1]["zero"] == ZERO
                if at_risk:
                    tabs[s]["risk"] += 1
                    if prior:
                        _add(tabs[s, "prior"], out)
                for k in ARMS:
                    kept = prior and z[k]["status"] == ZERO
                    assert ar[k]["decision"]["fixed"][s] == (
                        "retained" if kept else "failed"
                    )
                    if kept:
                        votes[k].append(s)
                        _add(tabs[s, k, "all"], out)
                    if not at_risk:
                        continue
                    angle = band if s == "plus" else 5 - band
                    tabs[s, k, angle]["n"] += 1
                    if kept:
                        _add(tabs[s, k, "risk"], out)
                        _add(tabs[s, k, angle], out)
                    else:
                        _add(tabs[s, k, "lost"], out)
                    if prior:
                        for name, event in (("blank", True), ("error", out["split"])):
                            pair = (z["SS"]["status"] == ZERO and event, kept and event)
                            for part in ("full", i // 4096):
                                tabs[s, k, name, part][pair] += 1
            for k, v in votes.items():
                tag = {0: "neither", 2: "both"}.get(len(v), v[0] if v else "")
                assert ar[k]["decision"]["choice"] == tag
                for part in ("all", band):
                    tabs["choice", k, part][tag] += 1
                    if len(v) == 1:
                        _add(tabs["unique", k, part], result[tag])
    assert len(streams) == 15 * N
    for s in SIGNS:
        saved = summary["sides"][s]
        assert saved["risk"] == tabs[s]["risk"]
        _check_counts(saved["prior"], tabs[s, "prior"])
        for k in ARMS:
            arm = saved["arms"][k]
            kept = tabs[s, k, "risk"]
            _check_counts(arm["risk_screen"], kept)
            _check_counts(arm["risk_screen"]["outside"], tabs[s, k, "lost"])
            _check_counts(arm["all_ids"], tabs[s, k, "all"])
            for band in range(6):
                t = arm["risk_bands"][str(30 * band)]
                assert t["n"] == tabs[s, k, band]["n"]
                _check_counts(t, tabs[s, k, band])
            for name, limit in arm["limits"].items():
                _check_limit(
                    limit, kept[name], saved["risk"] if name == "kept" else kept["kept"]
                )
            for name in ("blank", "error"):
                parts = [("full", arm["comparison"])]
                if k == "IS":
                    parts.extend(enumerate(saved["halves"]))
                for part, q in parts:
                    tab = tabs[s, k, name, part]
                    counts = q[name]
                    assert sum(tab.values()) == counts["n"]
                    assert counts["neither"] == tab[False, False]
                    assert counts["both"] == tab[True, True]
                    assert counts["ss_only"] == tab[True, False]
                    assert counts["other_only"] == tab[False, True]
                    assert counts["unknown"] == 0
    for k in ARMS:
        for part in ("all", *range(6)):
            q = summary["unique"][k]
            result = q["all_ids"] if part == "all" else q["all_bands"][str(30 * part)]
            assert result["choices"] == tabs["choice", k, part]
            _check_counts(result, tabs["unique", k, part])
            assert result["blank_reads"] == 4 * sum(result["choices"].values())
        passed = all(
            limit["passed"]
            for s in SIGNS
            for limit in summary["sides"][s]["arms"][k]["limits"].values()
        )
        assert summary["reliability"][k] == ("met" if passed else "not_met")
    tab = tabs["plus", "IS", "error", "full"]
    d = tab[False, True] + tab[True, False]
    pvalue = binomtest(tab[False, True], d, alternative="greater").pvalue if d else 1.0
    assert summary["primary"]["p"] == pytest.approx(pvalue, abs=1e-20, rel=1e-12)
    assert summary["primary"]["status"] == (
        "increase_supported" if pvalue <= 0.025 else "increase_not_established"
    )
    assert summary["scientific_authority"] is False


def test_sealed_archives_and_retally(monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    from p4_blank_factorial import panel

    def forbid(*args, **kwargs):
        pytest.fail("simulation or live-source check in retally")

    for f in ("pilot", "target"):
        monkeypatch.setattr(panel.acquire, f, forbid)
    monkeypatch.setattr(panel, "inputs", forbid)
    seal = "faa4dd2f573a2ae7f854da010ed05bdbe814b49a80f0110f50842171682e961d"
    manifest = "9cabc61342cd9c34e379525faf3237ab682f0791dee5d3dceb95f4b66b3f7dec"
    assert sha256((P / "seal.json").read_bytes()).hexdigest() == seal
    assert sha256((E / "manifest.json").read_bytes()).hexdigest() == manifest
    summary = panel.retally(P, seal, E, manifest)
    assert summary["cohorts"] == N
    assert summary["observations"] == {
        "history": 786432,
        "blanks": 98304,
        "targets": 73728,
    }


def test_exploratory_slices_preserve_registered_denominators(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from p4_audits.blank_direction import recount

    summary = json.loads((E / "summary.json").read_bytes())
    bands = defaultdict(Counter)
    arms = defaultdict(Counter)
    for row in recount():
        s, k = row.pop("side"), row.pop("arm")
        band = str(row.pop("from_deg") // 30 * 30)
        del row["to_deg"]
        bands[s, k, band].update(row)
        arms[s, k].update(row)
    for s in SIGNS:
        for k in ARMS:
            study = summary["sides"][s]["arms"][k]
            for band, stored in study["risk_bands"].items():
                b = bands[s, k, band]
                assert b["at_risk"] == stored["n"]
                for metric in (
                    "kept",
                    "split",
                    "interval_failure",
                    "forward",
                    "reverse",
                ):
                    assert b[metric] == stored[metric]
            total = arms[s, k]
            assert (
                total["split_unique"] + total["split_both_signs_eligible"]
                == total["split"]
            )
            assert total["gained_vs_SS"] == study["comparison"]["blank"]["other_only"]
            assert total["lost_vs_SS"] == study["comparison"]["blank"]["ss_only"]
            assert total["split_with_role_miss"] == 0
    assert arms["plus", "II"]["split_both_signs_eligible"] == 7
    assert arms["minus", "II"]["split_both_signs_eligible"] == 12
