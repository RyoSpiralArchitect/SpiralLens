"""Guard live replay inventories and the retrospective, digest-matched supplement."""

from collections import Counter
import gzip
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_audits import prefix_coverage as coverage  # noqa: E402


@pytest.mark.parametrize(
    "study",
    [
        "blind_direction",
        "direction_projection",
        "constant_repeat",
        "zero_survival",
        "zero_persistence",
        "noise_renewal",
    ],
)
def test_audits_outside_acquisition_inventory(study):
    # Guard the collision, not a freeze of unrelated library changes. CI
    # verifies historical source digests against their acquisition commits.
    module = "blind_forecast" if study == "blind_direction" else study
    sources = import_module(f"p4_{module}.panel").inputs()["sources"]
    scripts = ROOT / "scripts"
    audits = [
        *scripts.glob("audit*p4*.py"),
        *scripts.glob("p4*audit*.py"),
        *scripts.glob("p4_audits/*.py"),
    ]
    assert len(audits) >= 2
    assert set(sources).isdisjoint(str(p.relative_to(ROOT)) for p in audits)


def test_in_budget_interval_failure_survives():
    # Development ID, not a registered draw.
    p = coverage.acq.prefix(76)
    r = coverage.replay(76)
    coverage.check(p, r)
    assert p["history"][-1]["states"]["minus"]["misses"] == {}
    (item,) = (
        row
        for row in r["cells"][-1]["coverage"]
        if row["state"] == "minus" and row["fixture"] == "reverse-d160"
    )
    assert item["lower"] > 0.16 and item["separation_covered"] is False
    assert item["center_covered"] is True
    r["cells"][-1]["rows_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="not the sealed"):
        coverage.check(p, r)


def recount():
    root = coverage.BASE
    totals = Counter()
    with (
        gzip.open(root / "pilot" / "forecasts.jsonl.gz", "rt") as original,
        gzip.open(root / coverage.FILE, "rt") as supplement,
    ):
        for c, line, other in zip(
            range(24100, 28196), original, supplement, strict=True
        ):
            p, r = json.loads(line), json.loads(other)
            assert p["cohort"] == r["cohort"] == c
            for radius, h, cell in zip(
                (0, 3, 6, 9, 12, 18, 24, 36), p["history"], r["cells"], strict=True
            ):
                assert h["micro"] == cell["micro"] == radius
                assert h["rows_sha256"] == cell["rows_sha256"]
                rows = cell["coverage"]
                assert len(rows) == 12
                assert {(row["state"], row["fixture"]) for row in rows} == {
                    (s, f)
                    for s in ("nominal", "plus", "minus")
                    for f in ("double", "pair-d160", "reverse-d160", "zero")
                }
                totals["cells"] += 1
                for row in rows:
                    s, f = row["state"], row["fixture"]
                    previous = h["states"][s]
                    if f == "zero":
                        assert row["status"] == previous["zero"]
                        assert (
                            row["center_covered"] is row["separation_covered"] is None
                        )
                        continue
                    totals["nonzero"] += 1
                    if f == "double":
                        assert row["status"] == previous["single"]
                        assert row["lower"] == previous["lower"]
                    lo, hi = row["lower"], row["upper"]
                    if lo is None:
                        assert hi is None and row["separation_covered"] is None
                        totals["unavailable"] += 1
                        continue
                    truth = 0 if f == "double" else 0.16
                    assert row["separation_covered"] is (lo <= truth <= hi)
                    assert type(row["center_covered"]) is bool
                    if not row["center_covered"]:
                        totals["center:" + f] += 1
                    if not row["separation_covered"]:
                        totals["separation:" + f] += 1
                    if not row["center_covered"] or not row["separation_covered"]:
                        totals["miss"] += 1
                        if f not in previous["misses"]:
                            totals["in_budget"] += 1
    return dict(totals)


def test_seal_matched_supplement():
    data = (coverage.BASE / coverage.FILE).read_bytes()
    assert (
        sha256(data).hexdigest()
        == "a4f289708e3bd8fd8ee2046a15584bea57febdeaaa21bfad1b1509235f72f60c"
    )
    assert recount() == {
        "cells": 32768,
        "nonzero": 294912,
        "separation:double": 1205,
        "separation:pair-d160": 167,
        "separation:reverse-d160": 197,
        "miss": 1569,
        "in_budget": 1567,
    }
