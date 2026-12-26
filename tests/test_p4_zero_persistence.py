"""Development IDs only: compatibility, identification, pairing, and chronology."""

from copy import deepcopy
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from p4_zero_persistence import acquire as acq, analysis, panel  # noqa: E402


def forbid(*args, **kwargs):
    pytest.fail("measurement stage crossed")


def test_parent_at_zero_and_frozen_pre_shift_subjects():
    baseline = acq.forecast.cohort_pilot(9)
    current = acq.cohort_pilot(9)
    assert current["blanks"][0]["blank"] == baseline["control"]
    assert acq.cohort_evaluation(9)["cells"][0]["rows"] == acq.parent.evaluation_rows(9)
    for i, (now, before) in enumerate(
        zip(current["subjects"], baseline["subjects"], strict=True)
    ):
        for key in ("pilot", "receipt", "eligibility", "budget", "token"):
            assert now[key] == before[key]
        for side in acq.SIDES:
            assert now[side] == before[side]["base"]
            for case in current["blanks"]:
                label = case["blank"][side]["label"]
                assert case["screened"][side][i] == (
                    now[side]["robust"] if label == "survive" else "abstain"
                )


@pytest.mark.parametrize("j", [0, 1])
def test_slots_roles_and_directions(j):
    def rng(seed):
        return np.random.default_rng(np.random.SeedSequence(seed))

    phi = 2 * pi * rng([20261226, 10, 0, j]).random()
    for r, d in acq.displacements(10, j).items():
        assert d == r * 1e-6 * complex(cos(phi), sin(phi))
    for stage in (1, 2):
        ns = acq.noises(10, j, stage)
        for i, role in enumerate(acq.ROLES):
            assert ns[role].shape == ((5, 5, 4, 25, 25)[i], 128, 3)
            seed = (
                [20261226, 10, stage, 1, i]
                if j
                else [20261206 if stage == 1 else 20261217, 10, stage, i]
            )
            np.testing.assert_array_equal(
                ns[role], rng(seed).normal(size=ns[role].shape)
            )
            assert not np.array_equal(ns[role], acq.noises(10, 1 - j, stage)[role])
            assert not np.array_equal(ns[role], acq.noises(10, j, 3 - stage)[role])


def test_raw_shift_only_in_backgrounds(monkeypatch):
    original = acq.parent._backgrounds
    seen = []

    def trace(offset, *args, **kwargs):
        seen.append((kwargs["pilot"], offset))
        return original(offset, *args, **kwargs)

    monkeypatch.setattr(acq.parent, "_backgrounds", trace)
    acq.cohort_pilot(9)
    acq.cohort_evaluation(9)
    shifts = [acq.displacements(9, j)[r] for j, r in panel.GRID]
    assert seen == [(True, d) for d in shifts] + [
        (False, d + acq.parent.command(state))
        for d in shifts
        for state in acq.parent.STATES
    ]


WIN = (("warn", "failed"), ("survive", "retained"))
LOSS = (("warn", "retained"), ("survive", "failed"))
TIE = (("warn", "failed"), ("warn", "retained"))


def test_exact_crossover_including_ties_and_missing():
    obs = [WIN] * 8 + [TIE] * 11
    z = analysis.zero_contrast(obs)
    assert z["upper_tail"] == 1 / 256 and z["two_sided"] == 1 / 128
    assert z["extra_hits"] == 8 and z["extra_per_opportunity"] == 8 / 38
    assert z["persistent"]["hits"] == 19 and z["redrawn"]["hits"] == 11
    assert analysis.zero_contrast([x[::-1] for x in obs]) == z
    assert analysis.zero_contrast([LOSS] * 8 + [TIE] * 11)["extra_hits"] == -8
    assert analysis.zero_contrast([TIE])["upper_tail"] == 1
    missing = analysis.zero_contrast(
        [WIN, (("unavailable", "failed"), ("warn", "unavailable"))]
    )
    assert missing["unavailable_cohorts"] == 1 and missing["upper_tail"] is None
    assert missing["persistent"]["hits"] == 1


def test_placebo_cutoff_and_nonmonotone_grid():
    win = analysis.zero_contrast([WIN] * 8)
    weak = analysis.zero_contrast([WIN] * 7)
    grid = {r: win for r in acq.RADII}
    assert analysis.boundary(grid)["status"] == "unevaluable"
    grid[0] = analysis.zero_contrast([TIE])
    assert analysis.boundary(grid)["sustained_from_micro"] == 3
    grid[12] = weak
    assert analysis.boundary(grid)["sustained_from_micro"] == 18
    grid[48] = weak
    assert analysis.boundary(grid)["status"] == "no_sustained_advantage"
    del grid[6]
    with pytest.raises(ValueError, match="incomplete"):
        analysis.boundary(grid)


def test_joint_gain_and_loss_saved_at_matched_withholding():
    cases = {
        "persistent": [
            ("loss", "gain", "abstain", "zero"),
            ("gain", "gain", "gain", None),
        ],
        "redrawn": [
            ("loss", "gain", "gain", "zero"),
            ("gain", "gain", "abstain", None),
        ],
    }
    c = analysis._costs(cases)
    for k in ("extra_wrong_prevented", "extra_correct_preserved"):
        assert c[k] == {"wins": 1, "ties": 0, "losses": 0}
    cases["redrawn"][1] = ("gain", "gain", "gain", None)
    with pytest.raises(ValueError, match="budget"):
        analysis._costs(cases)


def test_source_binding_replay_and_stage_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "COHORTS", (9, 10))
    pilot, evaluation = tmp_path / "pilot", tmp_path / "evaluation"
    with monkeypatch.context() as m:
        m.setattr(acq, "cohort_evaluation", forbid)
        m.setattr(acq.parent.precision, "acquire", forbid)
        m.setattr(acq.parent.frontier, "_counterfactual", forbid)
        seal = panel.seal_pilots(pilot)
        assert panel.seal_pilots(pilot, verify=True) == seal
        with pytest.raises(ValueError, match="wrong seal"):
            panel.evaluate(pilot, "bad", evaluation)
        m.setattr(panel, "inputs", lambda: {"stale": True})
        with pytest.raises(ValueError, match="live input"):
            panel.evaluate(pilot, seal, evaluation)
        assert not evaluation.exists()
    groups = panel.read_seal(pilot, seal, live=True)
    ordered = sorted(groups, key=lambda g: g["key"])
    for field, change, msg in (
        ("slot", 1, "grid"),
        ("micro", 4, "grid"),
        ("screened", dict.fromkeys(acq.SIDES, ["bad"] * 4), "screen"),
    ):
        changed = deepcopy(ordered)
        changed[0]["blanks"][0][field] = change
        with pytest.raises(ValueError, match=msg):
            panel.validate_table(changed)
    changed = deepcopy(ordered)
    slots = changed[0]["blanks"]
    slots[len(acq.RADII)]["blank"]["receipt"]["observed_sha256"]["ref"] = slots[0][
        "blank"
    ]["receipt"]["observed_sha256"]["ref"]
    with pytest.raises(ValueError, match="reused"):
        panel.validate_table(changed)
    changed = deepcopy(ordered)
    changed[1]["subjects"][0] = changed[0]["subjects"][0]
    with pytest.raises(ValueError, match="binding"):
        panel.validate_table(changed)
    block = acq.cohort_evaluation(9)
    block["cells"][1]["offset"][0] *= -1
    with pytest.raises(ValueError, match="displacement"):
        panel._check_block(9, groups[0], block, {r: {} for r in acq.RADII})
    with monkeypatch.context() as m:
        m.setattr(acq, "cohort_pilot", forbid)
        m.setattr(acq.forecast, "zero_forecast", forbid)
        m.setattr(acq.forecast, "screen", forbid)
        m.setattr(acq.bound, "projected", forbid)
        manifest = panel.evaluate(pilot, seal, evaluation)
        assert panel.evaluate(pilot, seal, evaluation, verify=True) == manifest
        with pytest.raises(FileExistsError):
            panel.evaluate(pilot, seal, evaluation)
        m.setattr(acq, "cohort_evaluation", forbid)
        m.setattr(acq, "displacements", forbid)
        m.setattr(acq, "noises", forbid)
        s = panel.retally(pilot, seal, evaluation, manifest)
        assert s["cohorts"] == 2 and s["opportunities_per_level"] == 4
        for level in s["levels"]:
            assert level["plus"]["cohorts"] == 2
            assert level["absolute"]["base"]["opportunities"] == 4
        (evaluation / panel.SHARDS[1]).write_bytes(b"tampered")
        with pytest.raises(ValueError, match="altered evaluation"):
            panel.retally(pilot, seal, evaluation, manifest)
        (pilot / panel.PILOT[1]).write_bytes(b"tampered")
        with pytest.raises(ValueError, match="altered forecasts"):
            panel.evaluate(pilot, seal, tmp_path / "bad")
