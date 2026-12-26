"""Audit the sealed comparison and reproduce the descriptive constant-disk floor."""

import json
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_direction_projection import panel  # noqa: E402

BASE = ROOT / "docs/data/p4_direction_projection"
PILOT_SHA = "c563636fc072448935b762378fda3539f205c64bdbe29e873dd32a411fb5a5ca"
EVAL_SHA = "2a7c099fa3db7795198ebadaea8e30eaa5e65ebd66c5864b99199104f4689967"


def test_archived_primary_and_member_custody():
    h = json.loads((BASE / "history.json").read_bytes())
    assert (h["pilot_seal_sha256"], h["evaluation_manifest_sha256"]) == (
        PILOT_SHA,
        EVAL_SHA,
    )
    s = panel.retally(BASE / "pilot", PILOT_SHA, BASE / "evaluation", EVAL_SHA)
    assert (
        s["cohort_count"],
        s["pilot_subject_count"],
        s["directional_forecast_count"],
        s["row_count"],
    ) == (256, 1024, 4096, 3072)
    p = s["primary"]
    assert p["transitions"] == {"gain": 94, "loss": 30, "both": 44, "neither": 88}
    assert (
        p["legacy"]["status"]
        == p["projected"]["status"]
        == p["paired"]["comparative_status"]
        == "not_supported"
    )
    assert p["paired"]["switches"]["gain"]["newly_correct"] == 4
    assert p["paired"]["wrong_direction_calls"] == {"legacy": 1, "projected": 1}
    assert not p["paired"]["any_projected_correct_loss"]


def test_archived_posthoc_floor_on_actual_losses():
    # Not a candidate forecast: remove every disk except c analytically and
    # ask if even this optimistic subproblem could guarantee a negative sign.
    pilots = {
        x["token"]: x
        for x in panel.read_seal(BASE / "pilot", PILOT_SHA, require_live_inputs=False)
    }
    blocks = panel.old.unpack((BASE / "evaluation/cohorts.jsonl.gz").read_bytes())
    shrinkage, loss_floor = [], []
    for block in blocks:
        rows = {(r["fixture"], r["state"]): r for r in block}

        def joint(state):
            pair, one, zero = (rows[f, state] for f in ("pair-d160", "double", "zero"))
            return (
                all(r["external_ok"] and r["site_ok"] for r in (pair, one, zero))
                and pair["status"] == "two_required_in_family"
                and one["status"] == "one_not_excluded"
                and zero["status"] == "zero_not_excluded"
                and all(
                    r[k]
                    for r in (pair, one)
                    for k in ("center_covered", "separation_covered")
                )
            )

        x = pilots[rows["pair-d160", "plus"]["token"]]
        old, new = (x[m]["plus"] for m in ("legacy", "projected"))
        shrinkage.append(1 - (new["hi"] - new["lo"]) / (old["hi"] - old["lo"]))
        if joint("nominal") and not joint("plus"):
            upper = new["s"] + 2 * 125e-6 * x["pilot"]["projected"]["rc"]
            loss_floor.append(upper >= -1e-20)
    assert len(shrinkage) == 256 and min(shrinkage) > 0
    assert round(median(shrinkage) * 100, 2) == 3.77
    assert len(loss_floor) == 30 and all(loss_floor)
