import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_blind_forecast import panel  # noqa: E402


def test_two_phase_custody_and_replay(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9, 10))
    pilot, evaluation = tmp_path / "pilot", tmp_path / "evaluation"
    evaluator = panel.acquire.evaluation_rows
    with monkeypatch.context() as m:
        m.setattr(
            panel.acquire,
            "evaluation_rows",
            lambda *_: pytest.fail("evaluation before freeze"),
        )
        sha = panel.seal_pilots(pilot)
        assert panel.seal_pilots(pilot, verify=True) == sha
        with pytest.raises(ValueError, match="wrong pilot seal"):
            panel.evaluate(pilot, "incorrect", evaluation)
        assert not evaluation.exists()
        with pytest.raises(FileExistsError):
            panel.seal_pilots(pilot)
        with monkeypatch.context() as n:
            n.setattr(panel, "inputs", lambda: {"substituted": True})
            with pytest.raises(ValueError, match="inputs do not match"):
                panel.evaluate(pilot, sha, evaluation)
    with monkeypatch.context() as m:
        m.setattr(
            panel.predict,
            "predict",
            lambda *_: pytest.fail("evaluation recomputed a forecast"),
        )
        m.setattr(
            panel.acquire,
            "pilot_rows",
            lambda *_: pytest.fail("pilot regenerated in evaluation"),
        )
        result = panel.evaluate(pilot, sha, evaluation)
        assert panel.evaluate(pilot, sha, evaluation, verify=True) == result
        m.setattr(
            panel.acquire,
            "evaluation_rows",
            lambda *_: pytest.fail("retally redrew noise"),
        )
        assert panel.retally(pilot, sha, evaluation, result) == json.loads(
            (evaluation / "summary.json").read_bytes()
        )
    block = evaluator(9)
    block[0]["token"] = block[1]["token"]
    with pytest.raises(ValueError, match="misbound"):
        panel.validate_block(9, block)
    (pilot / "forecasts.jsonl.gz").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="bytes changed"):
        panel.evaluate(pilot, sha, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
