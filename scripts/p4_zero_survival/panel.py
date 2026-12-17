"""Seal independent zero and both4 pilots before opening shared outcomes."""

import argparse
import json
from pathlib import Path

from p4_blind_forecast import acquire as shared, panel as archive
from p4_constant_repeat import panel as previous
from p4_direction_projection.panel import PILOT, EVALUATION, _publish

from . import analysis, forecast

PLAN = "docs/P4_ZERO_SURVIVAL_PLAN.md"
PLAN_SHA = "869ab92a3732a53c4ffcdbef2f2ee519ad0b414b4f23b15a2065b733977098e1"
COHORTS = tuple(range(20100, 21124))
SCHEMA = "p4.zero-survival"


def inputs():
    if archive.digest((archive.ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("zero-survival registration changed")
    lock = previous.inputs()
    lock["sources"].update(
        {
            PLAN: PLAN_SHA,
            **{
                str(p.relative_to(archive.ROOT)): archive.digest(p.read_bytes())
                for p in sorted(Path(__file__).resolve().parent.glob("*.py"))
            },
        }
    )
    lock.update(
        schema=SCHEMA + ".inputs.v1",
        cohorts=list(COHORTS),
        arms=list(analysis.POLICIES),
        pair_pilot="both4",
        zero_namespace=forecast.ZERO_NAMESPACE,
        predictor="both4-with-independent-nominal-zero-screen",
    )
    lock["stage"]["zero_pilot"] = forecast.ZERO_STAGE
    return lock


def validate_table(table):
    wanted = {
        shared.token(c, "zero"): sorted(shared.token(c, f) for f in shared.FIXTURES)
        for c in COHORTS
    }
    if [g["key"] for g in table] != sorted(wanted):
        raise ValueError("incomplete or duplicate zero inventory")
    for group in table:
        subjects = group["subjects"]
        if [s["token"] for s in subjects] != wanted[group["key"]]:
            raise ValueError("subjects not paired with their own control")
        z = group["control"]
        hashes = z["receipt"]["observed_sha256"]
        if set(hashes) != set(shared.precision.ROLES) or len(set(hashes.values())) != 5:
            raise ValueError("invalid independent zero channels")
        for s in subjects:
            for role, raw in s["receipt"]["raw_sha256"].items():
                if (
                    hashes[role] in raw
                    or hashes[role] == s["receipt"]["used_sha256"][role]
                ):
                    raise ValueError("zero channel reused from pair pilot")
            for side in forecast.SIDES:
                decision = s[side]
                sign, label = decision["base"]["robust"], z[side]["label"]
                if (
                    label not in forecast.ZERO_LABELS
                    or sign not in analysis.SIGNS
                    or decision["screened"]
                    != (sign if label == "survive" else "abstain")
                ):
                    raise ValueError("invalid screen in sealed forecast")


def _seal(lock, data):
    n = len(COHORTS)
    return archive.canonical(
        {
            "schema": SCHEMA + ".pilot.v1",
            "cohorts": n,
            "subjects": 4 * n,
            "signed_subjects_per_policy": 8 * n,
            "signed_zeros": 2 * n,
            "inputs_sha256": archive.digest(lock),
            "forecasts_sha256": archive.digest(data),
        }
    )


def seal_pilots(folder, *, verify=False):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = archive.canonical(inputs())
    table = sorted((forecast.cohort_pilot(c) for c in COHORTS), key=lambda g: g["key"])
    validate_table(table)
    data = archive.packed(table)
    if archive.canonical(inputs()) != lock:
        raise ValueError("pilot inputs changed")
    return _publish(folder, PILOT, (lock, data, _seal(lock, data)), verify)


def read_seal(folder, expected, *, live):
    archive.members(folder, PILOT)
    lock, data, stamp = ((folder / f).read_bytes() for f in PILOT)
    if archive.digest(stamp) != expected or stamp != _seal(lock, data):
        raise ValueError("wrong seal or altered pilot")
    if live and archive.canonical(inputs()) != lock:
        raise ValueError("live inputs differ from sealed pilots")
    table = archive.unpack(data)
    validate_table(table)
    return table


def _tally(table, blocks):
    rows = []
    for c, block in zip(COHORTS, blocks, strict=True):
        archive.validate_block(c, block)
        rows.extend(block)
    return archive.canonical(analysis.summarize(table, rows, cohorts=COHORTS))


def _manifest(expected, data, summary):
    return archive.canonical(
        {
            "schema": SCHEMA + ".evaluation.v1",
            "cohorts": len(COHORTS),
            "rows": 12 * len(COHORTS),
            "pilot_seal_sha256": expected,
            "cohorts_sha256": archive.digest(data),
            "summary_sha256": archive.digest(summary),
        }
    )


def evaluate(pilot, expected, folder, *, verify=False):
    table = read_seal(pilot, expected, live=True)
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    blocks = [shared.evaluation_rows(c) for c in COHORTS]
    summary = _tally(table, blocks)
    data = archive.packed(blocks)
    read_seal(pilot, expected, live=True)
    return _publish(
        folder, EVALUATION, (data, summary, _manifest(expected, data, summary)), verify
    )


def retally(pilot, expected, folder, manifest_digest):
    table = read_seal(pilot, expected, live=False)
    archive.members(folder, EVALUATION)
    data, summary, manifest = ((folder / f).read_bytes() for f in EVALUATION)
    if archive.digest(manifest) != manifest_digest or manifest != _manifest(
        expected, data, summary
    ):
        raise ValueError("evaluation does not match the sealed evidence")
    if _tally(table, archive.unpack(data)) != summary:
        raise ValueError("retally differs")
    return json.loads(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="phase", required=True)
    for action in ("seal", "evaluate", "retally"):
        cmd = sub.add_parser(action)
        cmd.add_argument("pilot", type=Path)
        if action != "seal":
            cmd.add_argument("output", type=Path)
            cmd.add_argument("--expect-seal", required=True)
        if action == "retally":
            cmd.add_argument("--expect-manifest", required=True)
        else:
            cmd.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.phase == "seal":
        print(seal_pilots(args.pilot, verify=args.verify))
    elif args.phase == "evaluate":
        print(evaluate(args.pilot, args.expect_seal, args.output, verify=args.verify))
    else:
        retally(args.pilot, args.expect_seal, args.output, args.expect_manifest)
        print(args.expect_manifest)
