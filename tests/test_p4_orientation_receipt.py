import gzip
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_orientation import panel  # noqa: E402


def test_development_campaign_and_corruption(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9,))
    target = tmp_path / "panel"
    seal = panel.run(target)
    assert panel.run(target, verify=True) == seal
    receipt = json.loads((target / "manifest.json").read_bytes())
    (raw,) = gzip.decompress((target / "cohorts.jsonl.gz").read_bytes()).splitlines()
    assert len(json.loads(raw)) == receipt["rows"] == 40
    assert receipt["uncompressed_cohort_sha256"] == {
        "9": hashlib.sha256(raw).hexdigest()
    }
    with pytest.raises(FileExistsError):
        panel.run(target)
    (target / "summary.json").write_bytes(b"mismatch")
    with pytest.raises(ValueError, match="replay differs"):
        panel.run(target, verify=True)
