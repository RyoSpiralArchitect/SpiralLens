"""Archive-only cross-check, independent of the registered transition scorer."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from math import cos, isclose, pi, sin
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_zero_survival import panel  # noqa: E402

BASE = ROOT / "docs/data/p4_zero_survival"
PILOT = BASE / "pilot"
EVAL = BASE / "evaluation"
SEAL = "37a3fe67d7708b4a4f03eee9850afda7eee84dd64f0f3a588a91c94dfb075824"
MANIFEST = "86d4de1fda5a8a651762e754038575392454dbd62dfbb986fa12d611dbebf2b8"


def test_published_retally():
    h = json.loads((BASE / "history.json").read_bytes())
    assert (
        h["pilot_seal_sha256"]
        == sha256((PILOT / "seal.json").read_bytes()).hexdigest()
        == SEAL
    )
    assert h["evaluation_manifest_sha256"] == MANIFEST
    s = panel.retally(PILOT, SEAL, EVAL, MANIFEST)
    assert (
        s["cohorts"],
        s["signed_subjects_per_policy"],
        s["signed_zeros"],
        s["evaluation_rows"],
    ) == (1024, 8192, 2048, 12288)
    t = s["primary"]
    assert t["status"] == "not_supported"
    assert (t["wrong_before"], t["wrong_after"], t["correct_forfeited"]) == (20, 17, 28)
    assert t["uniform_expected_withheld"]["wrong_on_loss"] == 43 * 20 / 504
    assert (
        s["zero_prediction"]["plus"]["uniform_expected_warning_hits"] == 77 * 70 / 1024
    )


def _joint(rows):
    pair = rows["pair-d160"]
    one = rows["double"]
    return (
        all(r["external_ok"] and r["site_ok"] for r in rows.values())
        and pair["status"] == "two_required_in_family"
        and one["status"] == "one_not_excluded"
        and rows["zero"]["status"] == "zero_not_excluded"
        and all(
            r[k] for r in (pair, one) for k in ("center_covered", "separation_covered")
        )
    )


def recount():
    with gzip.open(PILOT / "forecasts.jsonl.gz", "rt") as src:
        groups = {record["key"]: record for record in map(json.loads, src)}
    counts = Counter()
    matrix = Counter()
    losses = Counter()
    with gzip.open(EVAL / "cohorts.jsonl.gz", "rt") as src:
        for block in map(json.loads, src):
            before, after = (
                {r["fixture"]: r for r in block if r["state"] == state}
                for state in ("nominal", "plus")
            )
            group = groups.pop(before["zero"]["token"])
            z = group["control"]
            measured = z["measured"]
            assert measured["status"] == z["receipt"]["status"]
            for side, scale in (("plus", 125e-6), ("minus", -125e-6)):
                if measured["status"] in ("withheld", "common_mode_unidentified"):
                    assert z[side] == {"label": "unavailable", "margin": None}
                    continue
                b = scale * complex(cos(pi / 7), sin(pi / 7))
                margin = measured["rc"] - abs(complex(*measured["c"]) - b)
                assert isclose(z[side]["margin"], margin, abs_tol=1e-18)
                retain = measured["status"] == "zero_not_excluded" and margin >= 0
                assert z[side]["label"] == ("survive" if retain else "warn")
            (subject,) = [
                row
                for row in group["subjects"]
                if row["token"] == before["pair-d160"]["token"]
            ]
            reference = before["zero"]
            evaluation_hashes = [
                *reference["background_hashes"],
                reference["on_hash"],
                reference["off_hash"],
            ]
            assert not set(evaluation_hashes) & set(
                z["receipt"]["observed_sha256"].values()
            )
            for item in group["subjects"]:
                assert not set(evaluation_hashes) & {
                    h for vals in item["receipt"]["raw_sha256"].values() for h in vals
                }
            zero_calls = [before["zero"]["status"], after["zero"]["status"]]
            if any(
                k
                in (
                    "site_transfer_mismatch",
                    "witness_transfer_mismatch",
                    "common_mode_unidentified",
                )
                for k in zero_calls
            ):
                actual = "unavailable"
            else:
                actual = (
                    "retained" if zero_calls == ["zero_not_excluded"] * 2 else "failed"
                )
            alert = z["plus"]["label"]
            matrix[alert, actual] += 1
            old, new = subject["plus"]["base"]["robust"], subject["plus"]["screened"]
            assert new == (old if alert == "survive" else "abstain")
            event = {
                (True, True): "both",
                (False, False): "neither",
                (False, True): "gain",
                (True, False): "loss",
            }[_joint(before), _joint(after)]
            counts[event] += 1
            if event == "loss":
                losses[
                    after["pair-d160"]["status"], after["zero"]["status"], old, new
                ] += 1
            if old != new:
                assert new == "abstain"
                counts["suppressed"] += 1
                if event in ("both", "neither"):
                    counts["unchanged"] += 1
                else:
                    counts[("lost_" if old == event else "prevented_on_") + event] += 1
            if event in ("gain", "loss"):
                for name, call in (("base", old), ("screened", new)):
                    if call != "abstain":
                        counts[name + "_" + (event if call == event else "wrong")] += 1
    assert not groups
    return counts, matrix, losses


def test_transitions_and_control_overlap_from_archived_lines():
    counts, matrix, losses = recount()
    assert counts == {
        "gain": 388,
        "loss": 145,
        "both": 186,
        "neither": 305,
        "base_gain": 274,
        "screened_gain": 249,
        "base_loss": 46,
        "screened_loss": 43,
        "base_wrong": 20,
        "screened_wrong": 17,
        "suppressed": 43,
        "prevented_on_loss": 3,
        "lost_gain": 25,
        "lost_loss": 3,
        "unchanged": 12,
    }
    assert matrix == {
        ("survive", "retained"): 885,
        ("warn", "retained"): 69,
        ("survive", "failed"): 62,
        ("warn", "failed"): 8,
    }
    errors = {
        (p, z): sum(
            n
            for (pp, zz, old, _), n in losses.items()
            if old == "gain" and (pp, zz) == (p, z)
        )
        for p, z, _, _ in losses
    }
    assert (
        sum(errors.values())
        == errors["two_required_in_family", "curvature_unresolved"]
        == 20
    )
    assert losses["one_not_excluded", "zero_not_excluded", "loss", "abstain"] == 3
