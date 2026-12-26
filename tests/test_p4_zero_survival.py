"""Synthetic labels and development IDs only; no registered samples here."""

from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_zero_survival import analysis, forecast as f, panel  # noqa: E402


def test_nominal_proxy_sign_and_inclusive_disk_boundary():
    datum = {"status": "zero_not_excluded", "c": [0, 0.25], "rc": 0.75}
    assert f.zero_forecast(datum, 1j) == {"label": "survive", "margin": 0}
    assert f.zero_forecast(datum, -1j) == {"label": "warn", "margin": -0.5}
    fail = {**datum, "status": "curvature_unresolved"}
    assert f.zero_forecast(fail, 0.25j)["label"] == "warn"
    unavailable = {"status": "withheld", "c": None, "rc": None}
    assert f.zero_forecast(unavailable, 1j) == {"label": "unavailable", "margin": None}
    for extra in ("cohort", "theta", "token", "fixture", "pair_sign", "actual"):
        with pytest.raises(ValueError, match="allowlist"):
            f.zero_forecast({**datum, extra: 12}, 1j)
    for change in (
        {"rc": True},
        {"c": [1, 2]},
        {"rc": -1},
        {"c": [0, float("nan")]},
        {"rc": None},
    ):
        with pytest.raises(ValueError):
            f.zero_forecast({**datum, **change}, 1j)


@pytest.mark.parametrize("sign", ["gain", "loss", "abstain"])
def test_no_added_or_reversed_calls(sign):
    assert f.screen(sign, "survive") == sign
    for veto in ("warn", "unavailable"):
        assert f.screen(sign, veto) == "abstain"


def test_five_fresh_streams_and_exact_nominal_blank():
    noises = f._zero_noises(9)
    for i, (role, n) in enumerate(
        zip(f.parent.precision.ROLES, (5, 5, 4, 25, 25), strict=True)
    ):
        actual = noises[role]
        expected = np.random.default_rng(
            np.random.SeedSequence([20261217, 9, 2, i])
        ).normal(size=(n, 128, 3))
        np.testing.assert_array_equal(actual, expected)
        assert all(
            not np.array_equal(actual, f.parent._noises(9, stage)[role])
            for stage in (0, 1)
        )
    sim = f.parent.raw.parent.predecessor
    probes = sim.prior.background_probes(f.parent.k.SUPPORT)
    for c in (9, 10):
        reference, _ = sim.observe(f.parent.k.SUPPORT, sim.geometry(c, "zero"), 0.10)
        np.testing.assert_array_equal(probes, reference)
    ctrl = f.zero_pilot(9)
    assert ctrl["receipt"]["observed_sha256"]["on"] == f.parent.k.HASH(
        probes + 60e-6 * noises["on"]
    )
    assert set(ctrl["measured"]) == {"status", "c", "rc"}


def test_both4_identity_and_screen_only_change():
    group = f.cohort_pilot(9)
    for row, original in zip(group["subjects"], f.repeat.pilot_rows(9), strict=True):
        data = original["arms"]["both4"]
        assert row["token"] == original["token"]
        assert {k: row[k] for k in data} == data
        for side in f.SIDES:
            decision = row[side]
            assert decision["base"] == f.bound.projected(
                data["pilot"], f.parent.command(side)
            )
            assert decision["screened"] == f.screen(
                decision["base"]["robust"], group["control"][side]["label"]
            )


def test_warning_costs_and_uniform_denominator():
    cases = (
        [("gain", "gain", "gain", None)] * 11
        + [("gain", "gain", "abstain", None)]
        + [("loss", "loss", "abstain", "pair")]
        + [("loss", "gain", "abstain", "zero")]
        + [("loss", "abstain", "abstain", "pair")] * 10
        + [("both", "gain", "abstain", None), ("neither", "gain", "gain", None)]
    )
    t = analysis.tradeoff(cases)
    assert (t["base_called"], t["new_abstentions"]) == (16, 4)
    assert t["withheld_breakdown"] == {
        "correct_gain": 1,
        "correct_loss": 1,
        "wrong_on_gain": 0,
        "wrong_on_loss": 1,
        "both": 1,
        "neither": 0,
    }
    assert t["wrong_prevented"] == 1 and t["correct_forfeited"] == 2
    assert t["uniform_expected_withheld"]["wrong_on_loss"] == 0.25
    assert t["status"] == "not_supported"
    assert analysis.tradeoff(cases[1:])["status"] == "unevaluable"
    cases[11:13] = [("gain", "gain", "gain", None), ("loss", "loss", "loss", "pair")]
    assert analysis.tradeoff(cases)["status"] == "supported"
    with pytest.raises(ValueError, match="reverse or add"):
        analysis.tradeoff([("gain", "gain", "loss", None)])


def test_no_calls_and_no_baseline_errors_are_unevaluable():
    cases = [
        ("gain", "abstain", "abstain", None),
        ("loss", "abstain", "abstain", "zero"),
    ] * 12
    result = analysis.tradeoff(cases)
    assert result["status"] == "unevaluable"
    assert set(result["uniform_expected_withheld"].values()) == {None}
    assert (
        analysis.tradeoff(
            [("gain", "gain", "gain", None), ("loss", "loss", "loss", "pair")] * 12
        )["status"]
        == "unevaluable"
    )


def test_zero_prediction_not_a_joint_switch_or_a_gate():
    observations = [
        ("warn", "retained"),
        ("warn", "failed"),
        ("survive", "failed"),
        ("unavailable", "retained"),
        ("survive", "unavailable"),
    ]
    t = analysis._zero_table(observations)
    assert t["observed_failures"] == t["warned"] == 2
    assert t["forecast_by_outcome"]["warn"]["failed"] == 1
    assert t["uniform_expected_warning_hits"] == 0.8


def forbidden(*args, **kwargs):
    pytest.fail("phase crossing")


def test_seal_replay_and_rejections(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9, 10))
    pilot, evaluation = tmp_path / "pilot", tmp_path / "evaluation"
    with monkeypatch.context() as m:
        m.setattr(panel.shared, "evaluation_rows", forbidden)
        m.setattr(panel.shared.frontier, "_counterfactual", forbidden)
        m.setattr(panel.shared.precision, "acquire", forbidden)
        seal = panel.seal_pilots(pilot)
        assert panel.seal_pilots(pilot, verify=True) == seal
        with pytest.raises(ValueError, match="wrong seal"):
            panel.evaluate(pilot, "incorrect", evaluation)
        table = panel.read_seal(pilot, seal, live=True)
        tampered = deepcopy(table)
        tampered[0]["subjects"][0] = tampered[1]["subjects"][0]
        with pytest.raises(ValueError, match="own control"):
            panel.validate_table(tampered)
        altered = deepcopy(table)
        entry = altered[0]["subjects"][0]
        altered[0]["control"]["receipt"]["observed_sha256"]["on"] = entry["receipt"][
            "raw_sha256"
        ]["on"][0]
        with pytest.raises(ValueError, match="reused"):
            panel.validate_table(altered)
        table[0]["subjects"][0]["plus"]["screened"] = "bad"
        with pytest.raises(ValueError, match="invalid screen"):
            panel.validate_table(table)
        m.setattr(panel, "inputs", lambda: {"stale": True})
        with pytest.raises(ValueError, match="live inputs"):
            panel.evaluate(pilot, seal, evaluation)
        assert not evaluation.exists()
    with monkeypatch.context() as m:
        m.setattr(f, "zero_forecast", forbidden)
        m.setattr(f, "cohort_pilot", forbidden)
        m.setattr(f.bound, "projected", forbidden)
        receipt = panel.evaluate(pilot, seal, evaluation)
        assert panel.evaluate(pilot, seal, evaluation, verify=True) == receipt
        with pytest.raises(FileExistsError):
            panel.evaluate(pilot, seal, evaluation)
        m.setattr(panel.shared, "evaluation_rows", forbidden)
        s = panel.retally(pilot, seal, evaluation, receipt)
        assert s["cohorts"] == 2 and s["signed_zeros"] == 4
        assert s["evaluation_rows"] == 24 and s["signed_subjects_per_policy"] == 16
        with pytest.raises(ValueError, match="sealed evidence"):
            panel.retally(pilot, seal, evaluation, "wrong")
        (pilot / "forecasts.jsonl.gz").write_bytes(b"altered")
        with pytest.raises(ValueError, match="altered pilot"):
            panel.evaluate(pilot, seal, tmp_path / "bad")
