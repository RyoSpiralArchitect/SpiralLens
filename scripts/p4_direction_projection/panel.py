"""Freeze paired method predictions, then score the unchanged independent evaluation."""

import argparse
import json
from pathlib import Path

from p4_blind_forecast import acquire, panel as old, predict as legacy
from . import analysis, bound

ROOT = old.ROOT
PLAN = "docs/P4_DIRECTION_PROJECTION_PLAN.md"
PLAN_SHA = "d221b0e64779df6bc87301ea283f09f88245b2f28aa4280167985be888f41fcc"
COHORTS = tuple(range(18100, 18356))
METHODS = ("legacy", "projected")
SIDES = ("plus", "minus")
PILOT = ("inputs.json", "forecasts.jsonl.gz", "seal.json")
EVALUATION = ("cohorts.jsonl.gz", "summary.json", "manifest.json")


def sources():
    if old.digest((ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("directional projection registration changed")
    return {
        **old.sources(),
        PLAN: PLAN_SHA,
        **{
            str(p.relative_to(ROOT)): old.digest(p.read_bytes())
            for p in sorted(Path(__file__).resolve().parent.glob("*.py"))
        },
    }


def inputs():
    # Inherit the frozen experiment environment and role namespaces. The new
    # cohort IDs alone ensure new stage/role RNG keys *and* new geometry.
    return {
        **old.inputs(),
        "schema": "p4.direction-projection.inputs.v1",
        "cohorts": list(COHORTS),
        "methods": list(METHODS),
        "sources": sources(),
    }


def pilot_rows(cohort):
    """One nominal readout per subject, two allowlisted views of that same readout."""
    noises = acquire._noises(cohort, 0)
    bgs = acquire._backgrounds(0j, noises, pilot=True)
    ref, budget, _, ext, site = acquire.precision.checks(bgs, "sharp", "F4")
    admitted = ext["supported"] and site["supported"]
    rows = []
    for f in acquire.FIXTURES:
        geometry = acquire.raw.parent.predecessor.geometry(cohort, f)
        probes, _ = acquire.raw.parent.predecessor.observe(
            acquire.k.SUPPORT, geometry, 0.10
        )
        channel = acquire._measure_pilot(probes, noises["on"])
        result = (
            acquire.k.infer(
                channel.values["F4"], ref, budget, channel.bounds["sharp"]["F4"]
            )
            if admitted
            else None
        )
        rows.append(
            {
                "token": acquire.token(cohort, f),
                "pilot": {
                    "legacy": legacy.extract_readout(result),
                    "projected": bound.extract(result),
                },
                "measurement_receipt": {
                    "external_ok": ext["supported"],
                    "site_ok": site["supported"],
                    "background_hashes": [c.digest for c in bgs[:3]],
                    "on_hash": channel.digest,
                    "off_hash": bgs[3].digest,
                    "readout_seal": result["readout_seal_sha256"] if admitted else None,
                    "external_seal": ext["transfer_seal_sha256"],
                    "site_seal": site["site_seal_sha256"],
                    "budget_seal": budget["budget_seal_sha256"],
                },
            }
        )
    return sorted(rows, key=lambda row: row["token"])


def validate_table(table):
    tokens = [r["token"] for r in table]
    expected = sorted(acquire.token(c, f) for c in COHORTS for f in acquire.FIXTURES)
    if tokens != expected or len(set(tokens)) != len(COHORTS) * len(acquire.FIXTURES):
        raise ValueError("incomplete or misordered paired subject inventory")
    for r in table:
        if (
            set(r) != {"token", "pilot", "measurement_receipt", *METHODS}
            or set(r["pilot"]) != set(METHODS)
            or any(set(r[m]) != set(SIDES) for m in METHODS)
        ):
            raise ValueError("incomplete paired method table")


def _publish(folder, names, values, verify):
    for name, payload in zip(names, values, strict=True):
        old.publish(folder / name, payload, verify)
    old.members(folder, names)
    return old.digest(values[-1])


def seal_pilots(folder, *, verify=False):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = old.canonical(inputs())
    table = []
    for c in COHORTS:
        for r in pilot_rows(c):
            table.append(
                {
                    **r,
                    **{
                        m: {
                            side: fn(r["pilot"][m], acquire.command(side))
                            for side in SIDES
                        }
                        for m, fn in (
                            ("legacy", legacy.predict),
                            ("projected", bound.projected),
                        )
                    },
                }
            )
    table.sort(key=lambda r: r["token"])
    validate_table(table)
    data = old.packed(table)
    if old.canonical(inputs()) != lock:
        raise ValueError("inputs changed during pilot")
    receipt = old.canonical(
        {
            "schema": "p4.direction-projection.pilot.v1",
            "subjects": len(table),
            "predictions": len(METHODS) * len(SIDES) * len(table),
            "inputs_sha256": old.digest(lock),
            "forecasts_sha256": old.digest(data),
        }
    )
    return _publish(folder, PILOT, (lock, data, receipt), verify)


def read_seal(folder, expected, *, require_live_inputs):
    old.members(folder, PILOT)
    lock, data, receipt = [(folder / name).read_bytes() for name in PILOT]
    if old.digest(receipt) != expected:
        raise ValueError("wrong paired pilot seal")
    stamp = json.loads(receipt)
    if (stamp["schema"], stamp["inputs_sha256"], stamp["forecasts_sha256"]) != (
        "p4.direction-projection.pilot.v1",
        old.digest(lock),
        old.digest(data),
    ):
        raise ValueError("sealed input or forecast bytes changed")
    if require_live_inputs and old.canonical(inputs()) != lock:
        raise ValueError("pilot and evaluation inputs do not match")
    table = old.unpack(data)
    validate_table(table)
    if (stamp["subjects"], stamp["predictions"]) != (len(table), 4 * len(table)):
        raise ValueError("incorrect paired forecast dimensions")
    return table


def evaluate(pilot, expected, folder, *, verify=False):
    # No regenerated predictions; reject a stale/missing seal before any draws.
    table = read_seal(pilot, expected, require_live_inputs=True)
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    blocks = []
    for c in COHORTS:
        block = acquire.evaluation_rows(c)
        old.validate_block(c, block)
        blocks.append(block)
    rows = [r for block in blocks for r in block]
    summary = old.canonical(analysis.summarize(table, rows, cohorts=COHORTS))
    data = old.packed(blocks)
    read_seal(pilot, expected, require_live_inputs=True)
    manifest = old.canonical(
        {
            "schema": "p4.direction-projection.evaluation.v1",
            "pilot_seal_sha256": expected,
            "cohorts": len(COHORTS),
            "rows": len(rows),
            "cohorts_sha256": old.digest(data),
            "summary_sha256": old.digest(summary),
        }
    )
    return _publish(folder, EVALUATION, (data, summary, manifest), verify)


def retally(pilot, expected, folder, manifest_digest):
    """Use only the committed observation and forecast records to recompute the tally."""
    table = read_seal(pilot, expected, require_live_inputs=False)
    old.members(folder, EVALUATION)
    data, summary, manifest = [(folder / name).read_bytes() for name in EVALUATION]
    if old.digest(manifest) != manifest_digest:
        raise ValueError("wrong evaluation manifest")
    receipt = json.loads(manifest)
    if (
        receipt["schema"],
        receipt["pilot_seal_sha256"],
        receipt["cohorts_sha256"],
        receipt["summary_sha256"],
    ) != (
        "p4.direction-projection.evaluation.v1",
        expected,
        old.digest(data),
        old.digest(summary),
    ):
        raise ValueError(
            "evaluation not bound to archived observations and paired forecasts"
        )
    rows = []
    for c, block in zip(COHORTS, old.unpack(data), strict=True):
        old.validate_block(c, block)
        rows.extend(block)
    if (receipt["cohorts"], receipt["rows"]) != (len(COHORTS), len(rows)):
        raise ValueError("incorrect evaluation dimensions")
    if old.canonical(analysis.summarize(table, rows, cohorts=COHORTS)) != summary:
        raise ValueError("retally differs")
    return json.loads(summary)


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
