"""Use only development cohort 9 to exercise exact publication and replay."""

import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_transfer_frontier import panel  # noqa: E402


def test_small_campaign_roundtrip_and_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9,))
    campaign = tmp_path / "campaign"
    seal = panel.run(campaign)
    manifest = json.loads((campaign / "manifest.json").read_bytes())
    assert seal == hashlib.sha256((campaign / "manifest.json").read_bytes()).hexdigest()
    assert manifest["rows"] == 1116 and manifest["cohorts"] == 1
    assert (
        len(list(csv.DictReader(io.StringIO((campaign / "cells.csv").read_text()))))
        == 279
    )
    raw = gzip.decompress((campaign / "cohort-9.json.gz").read_bytes())
    assert (
        manifest["uncompressed_block_sha256"]["cohort-9.json.gz"]
        == hashlib.sha256(raw).hexdigest()
    )
    assert panel.run(campaign, verify=True) == seal
    with pytest.raises(FileExistsError):
        panel.run(campaign)
    (campaign / "inputs.json").write_bytes(b"changed")
    with pytest.raises(ValueError, match="replay differs"):
        panel.run(campaign, verify=True)
