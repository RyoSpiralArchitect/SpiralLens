"""Audit the committed record without generating cohorts or consulting live source hashes."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_blind_forecast import panel  # noqa: E402


def test_published_chain_and_primary_retally():
    base = ROOT / "docs/data/p4_blind_direction"
    h = json.loads((base / "history.json").read_bytes())
    assert (
        h["pilot_seal_sha256"]
        == "92a15e61b54691e1e5bc93ad9a8525a8f564e037b84be1ef2e36815e85bcac1a"
    )
    assert (
        h["evaluation_manifest_sha256"]
        == "80d90c180552b5347e8eeed04f95035d99013f50ff42fd1512368f15f4453914"
    )
    tally = panel.retally(
        base / "pilot",
        h["pilot_seal_sha256"],
        base / "evaluation",
        h["evaluation_manifest_sha256"],
    )
    p = tally["primary"]
    assert (
        tally["pilot_subject_count"],
        tally["directional_forecast_count"],
        tally["row_count"],
    ) == (1024, 2048, 3072)
    assert p["status"] == "not_supported" and p["cohorts"] == 256
    assert p["transitions"] == {"gain": 96, "loss": 37, "both": 35, "neither": 88}
    assert (
        p["robust"]["correct_gains"],
        p["robust"]["correct_losses"],
        p["robust"]["called"],
    ) == (45, 0, 64)
    assert tally["zero"]["negative_coefficient_patterns_by_state_reason"]["plus"][
        "active-curvature-not-separated-from-zero"
    ] == {"c": 13}
