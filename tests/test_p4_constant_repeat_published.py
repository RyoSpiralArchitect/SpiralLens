"""Audit the complete archived repeat panel without drawing synthetic noise."""

import gzip
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_constant_repeat import panel  # noqa: E402

BASE = ROOT / "docs/data/p4_constant_repeat"
ARMS = ("base", "on4", "ref4", "both4")


def test_archive_replays_primary_with_unchanged_denominators():
    h = json.loads((BASE / "history.json").read_bytes())
    expected = "bfc6e36a0b9dc347e55d2e3c4906ac5c2f01df3c1ce1df39af2ad3a9b65c629f"
    manifest = "1878304b98926642a0ba13f288f1ae8b9746babd09464505cd3038e3172024cb"
    assert (h["pilot_seal_sha256"], h["evaluation_manifest_sha256"]) == (
        expected,
        manifest,
    )
    s = panel.retally(BASE / "pilot", expected, BASE / "evaluation", manifest)
    assert (
        s["cohort_count"],
        s["pilot_subject_count"],
        s["directional_forecast_count"],
        s["row_count"],
    ) == (256, 1024, 8192, 3072)
    assert s["transitions"] == {"gain": 92, "loss": 33, "both": 45, "neither": 86}
    assert (
        s["primary"]["any_arm_correct_loss"]
        and s["primary"]["comparative_status"] == "not_supported"
    )
    assert s["primary"]["wrong_direction_calls"] == {"base": 5, "both4": 10}
    assert [s["absolute"][a]["robust"]["correct_losses"] for a in ARMS] == [0, 1, 0, 6]


def test_only_selected_raw_roles_and_constant_can_change():
    with gzip.open(BASE / "pilot/forecasts.jsonl.gz", "rt") as records:
        pilots = [json.loads(line) for line in records]
    assert len(pilots) == 1024
    for row in pilots:
        arms = row["arms"]
        for arm in ARMS:
            x = arms[arm]
            base = arms["base"]
            assert x["receipt"]["baseline"] == base["receipt"]["baseline"]
            raw = x["receipt"]["raw_sha256"]
            assert set(raw) == {"ref", "witness", "diagonal", "on", "off"}
            for role, reads in raw.items():
                repeat = (role == "on" and arm in ("both4", "on4")) or (
                    role in ("ref", "witness") and arm in ("both4", "ref4")
                )
                assert len(reads) == len(set(reads)) == (4 if repeat else 1)
                assert reads[0] == base["receipt"]["raw_sha256"][role][0]
                expect = arms["both4"] if repeat else base
                assert reads == expect["receipt"]["raw_sha256"][role]
                assert (
                    x["receipt"]["used_sha256"][role]
                    == expect["receipt"]["used_sha256"][role]
                )
            if x["eligibility"] == "eligible":
                assert base["eligibility"] == "eligible"
                for key in ("orientation", "active_a", "active_L", "rL", "ra"):
                    assert x["pilot"][key] == base["pilot"][key]
                assert x["pilot"]["rc"] == x["budget"]["rc"]
        for subset, side in (("on4", "on"), ("ref4", "reference")):
            other = "ref4" if subset == "on4" else "on4"
            if all(arms[a]["budget"] is not None for a in ARMS):
                assert arms[subset]["budget"][side] == arms["both4"]["budget"][side]
                assert arms[other]["budget"][side] == arms["base"]["budget"][side]


def test_primary_loss_modes_independent_of_scorer():
    # On an actual nominal→plus joint loss, check which part of the joint
    # changed; do not infer a pair loss merely from the combined outcome.
    with gzip.open(BASE / "pilot/forecasts.jsonl.gz", "rt") as f:
        pilots = {r["token"]: r["arms"] for r in map(json.loads, f)}
    counts = Counter()
    with gzip.open(BASE / "evaluation/cohorts.jsonl.gz", "rt") as f:
        for block in map(json.loads, f):
            states = {}
            for state in ("nominal", "plus"):
                rows = {r["fixture"]: r for r in block if r["state"] == state}
                pair, one, zero = [rows[k] for k in ("pair-d160", "double", "zero")]
                assert all(r["external_ok"] and r["site_ok"] for r in (pair, one, zero))
                assert one["status"] == "one_not_excluded" and all(
                    r[k]
                    for r in (one, pair)
                    for k in ("center_covered", "separation_covered")
                )
                states[state] = (
                    pair["status"] == "two_required_in_family",
                    zero["status"] == "zero_not_excluded",
                )
            if all(states["nominal"]) and not all(states["plus"]):
                key = states["plus"]
                counts[key] += 1
                sign = pilots[pair["token"]]["both4"]["plus"]["robust"]
                counts[key, sign] += 1
    assert counts[(False, True)] == 21 and counts[(True, False)] == 12
    assert counts[(False, False)] == 0
    assert counts[(False, True), "loss"] == 6 and counts[(True, False), "loss"] == 0
    assert counts[(True, False), "gain"] == 10 and counts[(False, True), "gain"] == 0
