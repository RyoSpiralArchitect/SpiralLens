"""From archived rows only: independent reconstruction of the crossover."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from math import cos, isclose, pi, sin
from pathlib import Path
import sys

from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_zero_persistence import panel  # noqa: E402

BASE = ROOT / "docs/data/p4_zero_persistence"
PILOT = BASE / "pilot"
EVAL = BASE / "evaluation"
SEAL = "1987080f6aeffaffda8e593904acb5193c0f2cfece68dd4fff0bc191b9e6c5a5"
MANIFEST = "68fd20d2a9d30cebb5cc6fc2172dc8916c0c6c88ded69df4e04f2a942aff703f"
RADII = (0, 3, 6, 9, 12, 18, 24, 36, 48)
GOLD = (
    # persisted hits, crossed hits, errors avoided (P,R), correct forfeited (P,R)
    (5, 8, 1, 1, 57, 57),
    (15, 11, 2, 1, 55, 58),
    (34, 17, 6, 0, 60, 70),
    (71, 37, 19, 7, 62, 88),
    (131, 66, 35, 13, 66, 106),
    (311, 141, 87, 33, 72, 153),
    (502, 237, 151, 59, 59, 183),
    (758, 369, 242, 109, 38, 217),
    (873, 445, 297, 140, 40, 237),
)


def test_published_receipts_and_retally():
    h = json.loads((BASE / "history.json").read_bytes())
    assert (
        h["pilot_seal_sha256"]
        == SEAL
        == sha256((PILOT / "seal.json").read_bytes()).hexdigest()
    )
    assert h["evaluation_manifest_sha256"] == MANIFEST
    s = panel.retally(PILOT, SEAL, EVAL, MANIFEST)
    assert (s["cohorts"], s["opportunities_per_level"]) == (1024, 2048)
    assert s["scientific_authority"] is False
    assert s["primary"] == {
        "status": "detected",
        "passing_micro": [9, 12, 18, 24, 36, 48],
        "sustained_from_micro": 9,
        "placebo_two_sided": 0.548828125,
        "per_radius_cutoff": 0.00625,
    }
    for r, level, expected in zip(RADII, s["levels"], GOLD, strict=True):
        assert r == level["micro"]
        z = level["plus"]
        a, b = level["costs"]["persistent"], level["costs"]["redrawn"]
        assert (
            z["persistent"]["hits"],
            z["redrawn"]["hits"],
            a["wrong_prevented"],
            b["wrong_prevented"],
            a["correct_forfeited"],
            b["correct_forfeited"],
        ) == expected
        assert a["status"] == b["status"] == "not_supported"


def _joint(rows):
    one, pair = rows["double"], rows["pair-d160"]
    return (
        all(r["external_ok"] and r["site_ok"] for r in rows.values())
        and one["status"] == "one_not_excluded"
        and pair["status"] == "two_required_in_family"
        and rows["zero"]["status"] == "zero_not_excluded"
        and all(r["center_covered"] and r["separation_covered"] for r in (one, pair))
    )


def _warn(control, side):
    datum = control["measured"]
    assert datum["status"] not in ("withheld", "common_mode_unidentified")
    b = (125e-6 if side == "plus" else -125e-6) * complex(cos(pi / 7), sin(pi / 7))
    margin = datum["rc"] - abs(complex(*datum["c"]) - b)
    assert isclose(margin, control[side]["margin"], abs_tol=1e-18)
    flag = datum["status"] != "zero_not_excluded" or margin < 0
    assert control[side]["label"] == ("warn" if flag else "survive")
    return flag


def _events(cell, subject, side):
    before, after = (
        {r["fixture"]: r for r in cell["rows"] if r["state"] == state}
        for state in ("nominal", side)
    )
    assert (
        subject["token"] == before["pair-d160"]["token"] == after["pair-d160"]["token"]
    )
    assert all(
        r["external_ok"] and r["site_ok"] and r["status"] != "common_mode_unidentified"
        for r in [before["zero"], after["zero"]]
    )
    failure = any(
        rows["zero"]["status"] != "zero_not_excluded" for rows in (before, after)
    )
    split = after["double"]["status"] == "two_required_in_family"
    event = {
        (True, False): "loss",
        (False, True): "gain",
        (True, True): "both",
        (False, False): "neither",
    }[_joint(before), _joint(after)]
    return failure, split, event


def _token(cohort, fixture):
    return sha256(
        f"spirallens.p4-blind-forecast.v1/20261206/{cohort}/{fixture}".encode("ascii")
    ).hexdigest()


def recount():
    with gzip.open(PILOT / "forecasts.jsonl.gz", "rt") as src:
        pilots = {g["key"]: g for g in map(json.loads, src)}
    counts = {r: Counter() for r in RADII}
    for half, name in enumerate(("first", "last")):
        ids = range(22100 + 512 * half, 22100 + 512 * (half + 1))
        with gzip.open(EVAL / (name + ".jsonl.gz"), "rt") as src:
            for c, g in zip(ids, map(json.loads, src), strict=True):
                assert g["cohort"] == c
                group = pilots.pop(_token(c, "zero"))
                ((index, subject),) = [
                    (i, s)
                    for i, s in enumerate(group["subjects"])
                    if s["token"] == _token(c, "pair-d160")
                ]
                cells = {(v["micro"], v["slot"]): v for v in g["cells"]}
                blanks = {(v["micro"], v["slot"]): v for v in group["blanks"]}
                assert len(cells) == len(blanks) == 18
                first = {}
                for r, t in counts.items():
                    _count_level(r, t, cells, blanks, index, subject, half, first)
    assert not pilots
    return counts


def _count_level(r, t, cells, blanks, index, subject, half, first):
    for side in ("plus", "minus"):
        call = subject[side]["robust"]
        warns = [_warn(blanks[r, j]["blank"], side) for j in (0, 1)]
        hits = [0, 0]
        for j in (0, 1):
            failure, split, event = _events(cells[r, j], subject, side)
            t[side, "warned"] += warns[j]
            t[side, "failures"] += failure
            t[side, "split"] += split
            t[side, "split_failed"] += split and failure
            t[side, "split_warned"] += split and warns[j]
            t[side, "split_cross"] += split and warns[1 - j]
            # Exploratory nesting only. A lower grid radius is not earlier time.
            key = (side, j)
            if failure and (*key, "failed") not in first:
                first[*key, "failed"] = r
                t[side, "first_failure"] += 1
            if split and (*key, "split") not in first:
                first[*key, "split"] = r
                t[side, "first_split"] += 1
                t[side, "lower_radius_failure"] += first.get((*key, "failed"), r) < r
            t[side, event] += 1
            for k in (0, 1):
                slot = j if k == 0 else 1 - j
                warn = warns[slot]
                hits[k] += warn and failure
                new = blanks[r, slot]["screened"][side][index]
                assert new == ("abstain" if warn else call)
                if call == "abstain" or side != "plus":
                    continue
                if event in ("both", "neither"):
                    category = event
                else:
                    category = ("correct_" if event == call else "wrong_on_") + event
                t[k, "called"] += 1
                if warn:
                    t[k, "withheld"] += 1
                    t[k, category] += 1
        t[side, "persistent"] += hits[0]
        t[side, "redrawn"] += hits[1]
        delta = hits[0] - hits[1]
        t[side, delta] += 1
        t[side, "half", half] += delta


def test_independent_archived_signs_and_costs():
    reports = json.loads((EVAL / "summary.json").read_bytes())["levels"]
    counts = recount()
    # Descriptive archive checks after opening outcomes; no adoption criterion.
    for side, totals, maximum in (
        ("plus", (999, 382, 373), (380, 373, 188)),
        ("minus", (1002, 355, 349), (353, 343, 147)),
    ):
        assert (
            tuple(
                sum(t[side, k] for t in counts.values())
                for k in ("first_failure", "first_split", "lower_radius_failure")
            )
            == totals
        )
        assert (
            tuple(counts[48][side, k] for k in ("split", "split_warned", "split_cross"))
            == maximum
        )
    for (r, t), level in zip(counts.items(), reports, strict=True):
        assert level["micro"] == r
        for side in ("plus", "minus"):
            z = level[side]
            assert (z["wins"], z["losses"], z["ties"]) == (
                t[side, 1],
                t[side, -1],
                t[side, 0],
            )
            discordant = t[side, 1] + t[side, -1]
            for alternative, key in (
                ("greater", "upper_tail"),
                ("two-sided", "two_sided"),
            ):
                p = (
                    binomtest(t[side, 1], discordant, alternative=alternative).pvalue
                    if discordant
                    else 1
                )
                assert isclose(p, z[key], rel_tol=1e-11, abs_tol=0)
            for name in ("persistent", "redrawn"):
                report = z[name]
                assert report["hits"] == t[side, name]
                assert report["warned"] == t[side, "warned"]
                assert report["failures"] == t[side, "failures"]
            assert (
                t[side, "split"]
                == level["evaluation_by_state"][side]["single_false_splits"]
            )
            assert t[side, "split_failed"] == t[side, "split"]
        for half, h in enumerate(level["plus_halves"]):
            assert h["extra_hits"] == t["plus", "half", half]
        for k, name in enumerate(("persistent", "redrawn")):
            cost = level["costs"][name]
            assert t[k, "called"] == cost["base_called"]
            assert t[k, "withheld"] == cost["new_abstentions"]
            for category, total in cost["withheld_breakdown"].items():
                assert total == t[k, category]
            for event, total in cost["events"].items():
                assert total == t["plus", event]
