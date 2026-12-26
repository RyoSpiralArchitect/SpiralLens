import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_direction_projection import panel  # noqa: E402


def test_new_pilot_reproduces_unchanged_reader_and_legacy_prediction():
    for new, old in zip(panel.pilot_rows(9), panel.acquire.pilot_rows(9), strict=True):
        assert new["token"] == old["token"]
        assert new["measurement_receipt"] == old["measurement_receipt"]
        assert new["pilot"]["legacy"] == old["pilot"]
        assert new["pilot"]["projected"]["status"] == old["pilot"]["status"]
        for s in panel.SIDES:
            old_sign = panel.legacy.predict(old["pilot"], panel.acquire.command(s))
            projected = panel.bound.projected(
                new["pilot"]["projected"], panel.acquire.command(s)
            )
            assert projected["point"] == old_sign["point"]
            assert projected["s"] == pytest.approx(old_sign["s"], abs=1e-20)


def test_pair_custody_and_fail_closed_before_evaluation(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9, 10))
    pilot, ev = tmp_path / "pilot", tmp_path / "evaluation"

    def fail(*_):
        pytest.fail("called forbidden phase")

    with monkeypatch.context() as m:
        m.setattr(panel.acquire, "evaluation_rows", fail)
        sha = panel.seal_pilots(pilot)
        assert panel.seal_pilots(pilot, verify=True) == sha
        table = panel.read_seal(pilot, sha, require_live_inputs=True)
        assert len(table) == 8
        assert json.loads((pilot / "seal.json").read_bytes())["predictions"] == 32
        for r in table:
            for side in panel.SIDES:
                assert r["legacy"][side] == panel.legacy.predict(
                    r["pilot"]["legacy"], panel.acquire.command(side)
                )
        with pytest.raises(ValueError, match="wrong paired pilot seal"):
            panel.evaluate(pilot, "wrong", ev)
        with pytest.raises(FileExistsError):
            panel.seal_pilots(pilot)
        with monkeypatch.context() as n:
            n.setattr(panel, "inputs", lambda: {})
            with pytest.raises(ValueError, match="inputs do not match"):
                panel.evaluate(pilot, sha, ev)
        assert not ev.exists()
    with monkeypatch.context() as m:
        m.setattr(panel, "pilot_rows", fail)
        m.setattr(panel.legacy, "predict", fail)
        m.setattr(panel.bound, "projected", fail)
        manifest = panel.evaluate(pilot, sha, ev)
        assert panel.evaluate(pilot, sha, ev, verify=True) == manifest
        m.setattr(panel.acquire, "evaluation_rows", fail)
        assert panel.retally(pilot, sha, ev, manifest) == json.loads(
            (ev / "summary.json").read_bytes()
        )
    table[0]["projected"].pop("plus")
    with pytest.raises(ValueError, match="incomplete paired method"):
        panel.validate_table(table)
    (pilot / "forecasts.jsonl.gz").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="bytes changed"):
        panel.evaluate(pilot, sha, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
