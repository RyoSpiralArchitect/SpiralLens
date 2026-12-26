"""Two-process acquisition; evaluation consumes the already sealed forecast table."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
import scipy

from p4_orientation import panel as prior
from . import acquire, analysis, predict

ROOT = Path(__file__).resolve().parents[2]
PLAN = "docs/P4_BLIND_DIRECTION_PLAN.md"
PLAN_SHA = "5b33ebca154925425bb7ea0ed3f55c9624f5eb7e51e7a1f6ff5ad34a9383bb2f"
COHORTS = tuple(range(17100, 17356))
canonical = prior.parent.canonical
publish = prior.parent.prior.publish


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    if digest((ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("blind registration changed")
    return {
        **prior.sources(),
        PLAN: PLAN_SHA,
        **{
            str(p.relative_to(ROOT)): digest(p.read_bytes())
            for p in sorted(Path(__file__).resolve().parent.glob("*.py"))
        },
    }


def inputs():
    return {
        "schema": "p4.blind-direction.inputs.v1",
        "cohorts": list(COHORTS),
        "states": ["nominal", "plus", "minus"],
        "fixtures": list(acquire.FIXTURES),
        "seed_namespace": 20261206,
        "stage": {"pilot": 0, "evaluation": 1},
        "sources": sources(),
        "environment": [
            platform.python_version(),
            np.__version__,
            scipy.__version__,
            platform.system(),
            platform.machine(),
        ],
        "scientific_authority": False,
    }


def packed(records):
    return gzip.compress(
        b"\n".join(map(canonical, records)) + b"\n", compresslevel=3, mtime=0
    )


def unpack(data):
    return [json.loads(line) for line in gzip.decompress(data).splitlines()]


def members(folder, names):
    if {p.name for p in folder.iterdir()} != set(names):
        raise ValueError(f"unexpected or missing members in {folder.name}")


def expected_tokens():
    return sorted(acquire.token(c, f) for c in COHORTS for f in acquire.FIXTURES)


def validate_table(table):
    tokens = [r["token"] for r in table]
    if tokens != expected_tokens() or len(set(tokens)) != len(COHORTS) * 4:
        raise ValueError("forecast inventory or ordering mismatch")
    if any(not {"pilot", "plus", "minus"} <= r.keys() for r in table):
        raise ValueError("incomplete sealed forecast")


def seal_pilots(folder, *, verify=False):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = canonical(inputs())
    table = []
    for c in COHORTS:
        for record in acquire.pilot_rows(c):
            if {"plus", "minus"} & record.keys():
                raise ValueError("pilot acquisition contained a prediction")
            table.append(
                {
                    **record,
                    **{
                        side: predict.predict(record["pilot"], acquire.command(side))
                        for side in ("plus", "minus")
                    },
                }
            )
    table.sort(key=lambda r: r["token"])
    validate_table(table)
    data = packed(table)
    if canonical(inputs()) != lock:
        raise ValueError("inputs changed during pilot")
    receipt = canonical(
        {
            "schema": "p4.blind-direction.pilot.v1",
            "subjects": len(table),
            "predictions": 2 * len(table),
            "inputs_sha256": digest(lock),
            "forecasts_sha256": digest(data),
        }
    )
    for name, payload in (
        ("inputs.json", lock),
        ("forecasts.jsonl.gz", data),
        ("seal.json", receipt),
    ):
        publish(folder / name, payload, verify)
    members(folder, ("inputs.json", "forecasts.jsonl.gz", "seal.json"))
    return digest(receipt)


def read_seal(folder, expected, *, require_live_inputs):
    members(folder, ("inputs.json", "forecasts.jsonl.gz", "seal.json"))
    receipt = (folder / "seal.json").read_bytes()
    if digest(receipt) != expected:
        raise ValueError("wrong pilot seal")
    stamp = json.loads(receipt)
    lock = (folder / "inputs.json").read_bytes()
    data = (folder / "forecasts.jsonl.gz").read_bytes()
    if (digest(lock), digest(data)) != (
        stamp["inputs_sha256"],
        stamp["forecasts_sha256"],
    ):
        raise ValueError("sealed input or forecast bytes changed")
    if require_live_inputs and canonical(inputs()) != lock:
        raise ValueError("pilot and evaluation inputs do not match")
    table = unpack(data)
    validate_table(table)
    if (stamp["subjects"], stamp["predictions"]) != (len(table), 2 * len(table)):
        raise ValueError("incorrect sealed dimensions")
    return table


def validate_block(c, block):
    wanted = {
        (st, f, acquire.token(c, f))
        for f in acquire.FIXTURES
        for st in ("nominal", "plus", "minus")
    }
    if (
        len(block) != len(wanted)
        or any(r["cohort"] != c for r in block)
        or {(r["state"], r["fixture"], r["token"]) for r in block} != wanted
    ):
        raise ValueError("incomplete or misbound evaluation block")


def evaluate(pilot, expected, folder, *, verify=False):
    # Validity and forecast custody must be established before *any* eval draw.
    table = read_seal(pilot, expected, require_live_inputs=True)
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    blocks = []
    for c in COHORTS:
        block = acquire.evaluation_rows(c)
        validate_block(c, block)
        blocks.append(block)
    rows = [r for block in blocks for r in block]
    tally = canonical(analysis.summarize(table, rows, cohorts=COHORTS))
    data = packed(blocks)
    read_seal(pilot, expected, require_live_inputs=True)
    receipt = canonical(
        {
            "schema": "p4.blind-direction.evaluation.v1",
            "pilot_seal_sha256": expected,
            "cohorts": len(COHORTS),
            "rows": len(rows),
            "cohorts_sha256": digest(data),
            "summary_sha256": digest(tally),
        }
    )
    for name, payload in (
        ("cohorts.jsonl.gz", data),
        ("summary.json", tally),
        ("manifest.json", receipt),
    ):
        publish(folder / name, payload, verify)
    members(folder, ("cohorts.jsonl.gz", "summary.json", "manifest.json"))
    return digest(receipt)


def retally(pilot, expected, folder, manifest_digest):
    """Audit persisted observations without drawing noise or consulting today's source lock."""
    table = read_seal(pilot, expected, require_live_inputs=False)
    members(folder, ("cohorts.jsonl.gz", "summary.json", "manifest.json"))
    manifest = (folder / "manifest.json").read_bytes()
    if digest(manifest) != manifest_digest:
        raise ValueError("wrong evaluation manifest")
    receipt = json.loads(manifest)
    data = (folder / "cohorts.jsonl.gz").read_bytes()
    tally = (folder / "summary.json").read_bytes()
    if (
        receipt["pilot_seal_sha256"],
        receipt["cohorts_sha256"],
        receipt["summary_sha256"],
    ) != (expected, digest(data), digest(tally)):
        raise ValueError("evaluation not bound to pilot and archived evidence")
    rows = []
    for c, block in zip(COHORTS, unpack(data), strict=True):
        validate_block(c, block)
        rows.extend(block)
    if (receipt["cohorts"], receipt["rows"]) != (len(COHORTS), len(rows)):
        raise ValueError("incorrect evaluation dimensions")
    if canonical(analysis.summarize(table, rows, cohorts=COHORTS)) != tally:
        raise ValueError("retally differs")
    return json.loads(tally)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="phase", required=True)
    seal = sub.add_parser("seal")
    seal.add_argument("pilot", type=Path)
    seal.add_argument("--verify", action="store_true")
    evaluate_cmd = sub.add_parser("evaluate")
    evaluate_cmd.add_argument("pilot", type=Path)
    evaluate_cmd.add_argument("output", type=Path)
    evaluate_cmd.add_argument("--expect-seal", required=True)
    evaluate_cmd.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.phase == "seal":
        print(seal_pilots(args.pilot, verify=args.verify))
    else:
        print(evaluate(args.pilot, args.expect_seal, args.output, verify=args.verify))
