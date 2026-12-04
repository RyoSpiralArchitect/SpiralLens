"""Non-campaign IDs only: independent phases, forecast custody, and archive-only tally."""

import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_constant_repeat import panel  # noqa: E402


def forbidden(*args, **kwargs):
    pytest.fail("operation belongs to a different acquisition phase")


def test_repeat_campaign_separates_phases_and_replays(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9, 10))
    pilot, evaluation = tmp_path / "pilot", tmp_path / "evaluation"
    with monkeypatch.context() as m:
        m.setattr(panel.experiment, "evaluation_rows", forbidden)
        seal = panel.seal_pilots(pilot)
        assert panel.seal_pilots(pilot, verify=True) == seal
        records = panel.read_seal(pilot, seal, require_live_inputs=True)
        assert len(records) == 8
        assert json.loads((pilot / "seal.json").read_bytes())["predictions"] == 64
        for record in records:
            for row in record["arms"].values():
                for sign in panel.SIDES:
                    assert row[sign] == panel.bound.projected(
                        row["pilot"], panel.experiment.command(sign)
                    )
        with pytest.raises(ValueError, match="wrong constant repeat pilot seal"):
            panel.evaluate(pilot, "wrong", evaluation)
        with monkeypatch.context() as n:
            n.setattr(panel, "inputs", lambda: {"new": "lock"})
            with pytest.raises(ValueError, match="inputs do not match"):
                panel.evaluate(pilot, seal, evaluation)
        assert not evaluation.exists()
        with pytest.raises(FileExistsError):
            panel.seal_pilots(pilot)

    with monkeypatch.context() as m:
        m.setattr(panel.acquire, "pilot_rows", forbidden)
        m.setattr(panel.bound, "projected", forbidden)
        manifest = panel.evaluate(pilot, seal, evaluation)
        assert panel.evaluate(pilot, seal, evaluation, verify=True) == manifest
        assert json.loads((evaluation / "manifest.json").read_bytes())["rows"] == 24
        m.setattr(panel.experiment, "evaluation_rows", forbidden)
        m.setattr(panel, "inputs", forbidden)
        assert panel.retally(pilot, seal, evaluation, manifest) == json.loads(
            (evaluation / "summary.json").read_bytes()
        )
        with pytest.raises(ValueError, match="wrong evaluation manifest"):
            panel.retally(pilot, seal, evaluation, "wrong")
    records[0]["arms"]["ref4"].pop("minus")
    with pytest.raises(ValueError, match="incomplete signed forecast"):
        panel.validate_table(records)
    (pilot / "forecasts.jsonl.gz").write_bytes(b"not the sealed forecasts")
    with monkeypatch.context() as m:
        m.setattr(panel.experiment, "evaluation_rows", forbidden)
        with pytest.raises(ValueError, match="bytes changed"):
            panel.evaluate(pilot, seal, tmp_path / "corrupt")
        assert not (tmp_path / "corrupt").exists()
