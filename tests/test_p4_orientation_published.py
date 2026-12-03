"""Check attribution, row membership and tally of the published cohort evidence."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p4_orientation import panel  # noqa: E402


def test_committed_campaign_is_bound_and_retallies():
    folder = ROOT / "docs/data/p4_orientation"
    receipt = (folder / "manifest.json").read_bytes()
    assert (
        sha256(receipt).hexdigest()
        == "eccd25f6378cac133bcafccd140d1f14c8975e2b9876d32726e7f97323335f78"
    )
    manifest = json.loads(receipt)
    assert (manifest["cohorts"], manifest["rows"]) == (64, 2560)
    assert {p.name for p in folder.iterdir()} == {
        *manifest["file_sha256"],
        "manifest.json",
    }
    for name, digest in manifest["file_sha256"].items():
        assert sha256((folder / name).read_bytes()).hexdigest() == digest
    inputs = json.loads((folder / "inputs.json").read_bytes())
    assert inputs["cohorts"] == list(panel.COHORTS)
    # The inputs bytes are bound above. Do not compare the archived source
    # digests to today's src/ tree; provenance is checked against the Git
    # objects at the acquisition commit, separately from retallying records.
    assert inputs["sources"][panel.PLAN] == panel.PLAN_SHA
    assert inputs["scientific_authority"] is False
    blocks = gzip.decompress((folder / "cohorts.jsonl.gz").read_bytes()).splitlines()
    rows = []
    for cohort, block in zip(panel.COHORTS, blocks, strict=True):
        assert (
            manifest["uncompressed_cohort_sha256"][str(cohort)]
            == sha256(block).hexdigest()
        )
        batch = json.loads(block)
        assert len(batch) == 40 and all(r["cohort"] == cohort for r in batch)
        rows.extend(batch)
    assert panel.summarize(rows, cohorts=panel.COHORTS) == json.loads(
        (folder / "summary.json").read_bytes()
    )
