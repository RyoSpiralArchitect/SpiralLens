"""Seal four pilot measurement allocations before scoring a common, unchanged evaluation."""

import argparse
import json
from pathlib import Path

from p4_blind_forecast import acquire as experiment, panel as archive
from p4_direction_projection import bound, panel as predecessor

from . import acquire, analysis

ROOT = archive.ROOT
PLAN = "docs/P4_CONSTANT_REPEAT_PLAN.md"
PLAN_SHA = "d860e0cb8659bd8298f49e9cec1d98ea5ec7c5ebfdc90718f92e18969af18900"
COHORTS = tuple(range(19100, 19356))
ARMS = ("base", "on4", "ref4", "both4")
SIDES = predecessor.SIDES
PILOT, EVALUATION = predecessor.PILOT, predecessor.EVALUATION
SCHEMA = "p4.constant-repeat"


def sources():
    if archive.digest((ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("constant repeat registration changed")
    return {
        **predecessor.sources(),
        PLAN: PLAN_SHA,
        **{
            str(p.relative_to(ROOT)): archive.digest(p.read_bytes())
            for p in sorted(Path(__file__).resolve().parent.glob("*.py"))
        },
    }


def inputs():
    return {
        **archive.inputs(),
        "schema": SCHEMA + ".inputs.v1",
        "cohorts": list(COHORTS),
        "arms": list(ARMS),
        "repeat_namespace": 20261207,
        "extra_raw_replicates": [1, 2, 3],
        "repeat_roles": ["on", "ref", "witness"],
        "predictor": "unchanged-direction-projection",
        "sources": sources(),
    }


def validate_table(table):
    tokens = [r["token"] for r in table]
    expected = sorted(
        experiment.token(c, f) for c in COHORTS for f in experiment.FIXTURES
    )
    if tokens != expected or len(set(tokens)) != len(COHORTS) * len(
        experiment.FIXTURES
    ):
        raise ValueError("incomplete or misordered paired subject inventory")
    for r in table:
        if set(r) != {"token", "arms"} or set(r["arms"]) != set(ARMS):
            raise ValueError("incomplete subject or arm inventory")
        for row in r["arms"].values():
            if (
                set(row) != {"pilot", "budget", "eligibility", "receipt", *SIDES}
                or set(row["pilot"]) != bound.FIELDS
                or not isinstance(row["eligibility"], str)
                or not isinstance(row["receipt"], dict)
                or (
                    row["budget"] is not None
                    and set(row["budget"])
                    != {"on", "reference", "disagreement", "witness", "numerical", "rc"}
                )
                or any(
                    not {"robust", "point", "reason", "lo", "hi"} <= row[s].keys()
                    for s in SIDES
                )
            ):
                raise ValueError("incomplete signed forecast or arm record")


def seal_pilots(folder, *, verify=False):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = archive.canonical(inputs())
    table = []
    for c in COHORTS:
        for r in acquire.pilot_rows(c):
            if set(r) != {"token", "arms"} or set(r["arms"]) != set(ARMS):
                raise ValueError("unexpected input arm inventory")
            arms = {}
            for name in ARMS:
                data = r["arms"][name]
                if set(data) != {"pilot", "budget", "eligibility", "receipt"}:
                    raise ValueError("malformed unsigned arm record")
                arms[name] = {
                    **data,
                    **{
                        s: bound.projected(data["pilot"], experiment.command(s))
                        for s in SIDES
                    },
                }
            table.append({"token": r["token"], "arms": arms})
    table.sort(key=lambda r: r["token"])
    validate_table(table)
    data = archive.packed(table)
    if archive.canonical(inputs()) != lock:
        raise ValueError("inputs changed during pilot")
    receipt = archive.canonical(
        {
            "schema": SCHEMA + ".pilot.v1",
            "subjects": len(table),
            "predictions": len(ARMS) * len(SIDES) * len(table),
            "inputs_sha256": archive.digest(lock),
            "forecasts_sha256": archive.digest(data),
        }
    )
    return predecessor._publish(folder, PILOT, (lock, data, receipt), verify)


def read_seal(folder, expected, *, require_live_inputs):
    archive.members(folder, PILOT)
    lock, data, receipt = [(folder / n).read_bytes() for n in PILOT]
    if archive.digest(receipt) != expected:
        raise ValueError("wrong constant repeat pilot seal")
    stamp = json.loads(receipt)
    if (stamp["schema"], stamp["inputs_sha256"], stamp["forecasts_sha256"]) != (
        SCHEMA + ".pilot.v1",
        archive.digest(lock),
        archive.digest(data),
    ):
        raise ValueError("sealed input or forecast bytes changed")
    if require_live_inputs and archive.canonical(inputs()) != lock:
        raise ValueError("pilot and evaluation inputs do not match")
    table = archive.unpack(data)
    validate_table(table)
    if (stamp["subjects"], stamp["predictions"]) != (
        len(table),
        len(ARMS) * len(SIDES) * len(table),
    ):
        raise ValueError("incorrect sealed forecast dimensions")
    return table


def _tally(table, blocks):
    rows = []
    for c, block in zip(COHORTS, blocks, strict=True):
        archive.validate_block(c, block)
        rows.extend(block)
    return archive.canonical(analysis.summarize(table, rows, cohorts=COHORTS)), len(
        rows
    )


def evaluate(pilot, expected, folder, *, verify=False):
    table = read_seal(pilot, expected, require_live_inputs=True)
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    blocks = [experiment.evaluation_rows(c) for c in COHORTS]
    summary, nrows = _tally(table, blocks)
    data = archive.packed(blocks)
    read_seal(pilot, expected, require_live_inputs=True)
    receipt = archive.canonical(
        {
            "schema": SCHEMA + ".evaluation.v1",
            "pilot_seal_sha256": expected,
            "cohorts": len(COHORTS),
            "rows": nrows,
            "cohorts_sha256": archive.digest(data),
            "summary_sha256": archive.digest(summary),
        }
    )
    return predecessor._publish(folder, EVALUATION, (data, summary, receipt), verify)


def retally(pilot, expected, folder, manifest_digest):
    """Retally archived bytes only; no new pilot or evaluation measurements."""
    table = read_seal(pilot, expected, require_live_inputs=False)
    archive.members(folder, EVALUATION)
    data, summary, manifest = [(folder / n).read_bytes() for n in EVALUATION]
    if archive.digest(manifest) != manifest_digest:
        raise ValueError("wrong evaluation manifest")
    receipt = json.loads(manifest)
    if (
        receipt["schema"],
        receipt["pilot_seal_sha256"],
        receipt["cohorts_sha256"],
        receipt["summary_sha256"],
    ) != (
        SCHEMA + ".evaluation.v1",
        expected,
        archive.digest(data),
        archive.digest(summary),
    ):
        raise ValueError("evaluation not bound to forecast seal and archived outcomes")
    tally, nrows = _tally(table, archive.unpack(data))
    if (receipt["cohorts"], receipt["rows"]) != (
        len(COHORTS),
        nrows,
    ) or tally != summary:
        raise ValueError("retally differs from archived summary or dimensions")
    return json.loads(tally)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="phase", required=True)
    seal = sub.add_parser("seal")
    seal.add_argument("pilot", type=Path)
    seal.add_argument("--verify", action="store_true")
    for name in ("evaluate", "retally"):
        cmd = sub.add_parser(name)
        cmd.add_argument("pilot", type=Path)
        cmd.add_argument("output", type=Path)
        cmd.add_argument("--expect-seal", required=True)
        if name == "retally":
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
