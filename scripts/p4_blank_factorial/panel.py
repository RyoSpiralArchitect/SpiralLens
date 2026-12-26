"""Seal zero-only policies, then acquire the common targets in a separate process."""

import argparse
import gzip
from io import BytesIO
import json
from pathlib import Path
import sys

from p4_noise_renewal import panel as parent
from p4_direction_projection.panel import PILOT, EVALUATION, _publish

from . import acquire, analysis, links, policy

archive = parent.archive
PLAN = "docs/P4_BLANK_FACTORIAL_PLAN.md"
PLAN_SHA = "a582199f4ce19871503f63d410a1d3740c0d7e58fad04a8051958970b1d3bc25"
COHORTS = tuple(range(30100, 38292))
SCHEMA = "p4.blank-factorial"


def inputs():
    if archive.digest((archive.ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("factorial plan changed")
    lock = parent.inputs()
    lock["sources"][PLAN] = PLAN_SHA
    for p in sorted(Path(__file__).resolve().parent.glob("*.py")):
        lock["sources"][str(p.relative_to(archive.ROOT))] = archive.digest(
            p.read_bytes()
        )
    del lock["zero_namespace"], lock["stage"]["zero_pilot"]
    lock["stage"]["replacement"] = acquire.BLANK_STAGE
    lock.update(
        schema=SCHEMA + ".inputs.v1",
        cohorts=list(COHORTS),
        arms=list(policy.ARMS),
        predictor="signed-prior-and-live-blank",
        primary="plus:IS-minus-SS:admitted-first-split",
        secondary="unique-sign-or-abstain",
        noise_order=["on", "background"],
        limit_tail=policy.LIMIT_TAIL,
    )
    return lock


def _pilot(c):
    p = acquire.pilot(c)
    links.validate_pilot(c, p, set())
    return archive.canonical(p) + b"\n"


def _target(c):
    return archive.canonical(acquire.target(c)) + b"\n"


def _collect(fn, workers):
    b = BytesIO()
    with gzip.GzipFile(fileobj=b, mode="wb", compresslevel=6, mtime=0) as out:
        for i, line in enumerate(parent.previous._map(fn, COHORTS, workers), 1):
            out.write(line)
            if i % 512 == 0:
                print(f"Collected {i}/{len(COHORTS)}", file=sys.stderr, flush=True)
    return b.getvalue()


def _seal(lock, data):
    return archive.canonical(
        {
            "schema": SCHEMA + ".pilot.v1",
            "cohorts": len(COHORTS),
            "history_rows": 96 * len(COHORTS),
            "blank_rows": 12 * len(COHORTS),
            "inputs_sha256": archive.digest(lock),
            "forecasts_sha256": archive.digest(data),
        }
    )


def _pilots(data):
    seen = set()
    with gzip.GzipFile(fileobj=BytesIO(data)) as stream:
        for c, line in zip(COHORTS, stream, strict=True):
            p = json.loads(line)
            links.validate_pilot(c, p, seen)
            yield p


def seal_pilots(folder, *, verify=False, workers=1):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = archive.canonical(inputs())
    data = _collect(_pilot, workers)
    for _ in _pilots(data):
        pass
    if archive.canonical(inputs()) != lock:
        raise ValueError("pilot inputs changed")
    return _publish(folder, PILOT, (lock, data, _seal(lock, data)), verify)


def read_seal(folder, expected, *, live):
    archive.members(folder, PILOT)
    lock, data, stamp = ((folder / n).read_bytes() for n in PILOT)
    if archive.digest(stamp) != expected or stamp != _seal(lock, data):
        raise ValueError("wrong seal or altered pilot")
    if live and lock != archive.canonical(inputs()):
        raise ValueError("live input mismatch")
    return data


def _manifest(expected, data, summary):
    return archive.canonical(
        {
            "schema": SCHEMA + ".evaluation.v1",
            "cohorts": len(COHORTS),
            "rows": 9 * len(COHORTS),
            "pilot_seal_sha256": expected,
            "cohorts_sha256": archive.digest(data),
            "summary_sha256": archive.digest(summary),
        }
    )


def _tally(pilots, data):
    def checked():
        with gzip.GzipFile(fileobj=BytesIO(data)) as stream:
            for p, line in zip(_pilots(pilots), stream, strict=True):
                e = json.loads(line)
                links.validate_target(p, e)
                yield p, e

    return archive.canonical(analysis.summarize(checked()))


def evaluate(pilot, expected, folder, *, verify=False, workers=1):
    # Semantic checks of every signed choice precede even the first target.
    pilots = read_seal(pilot, expected, live=True)
    for _ in _pilots(pilots):
        pass
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    data = _collect(_target, workers)
    summary = _tally(pilots, data)
    read_seal(pilot, expected, live=True)
    return _publish(
        folder, EVALUATION, (data, summary, _manifest(expected, data, summary)), verify
    )


def retally(pilot, expected, folder, manifest_digest):
    pilots = read_seal(pilot, expected, live=False)
    archive.members(folder, EVALUATION)
    data, summary, stamp = ((folder / n).read_bytes() for n in EVALUATION)
    if archive.digest(stamp) != manifest_digest or stamp != _manifest(
        expected, data, summary
    ):
        raise ValueError("altered evaluation manifest or evidence")
    if _tally(pilots, data) != summary:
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
            cmd.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    args = parser.parse_args()
    if args.phase == "seal":
        print(seal_pilots(args.pilot, verify=args.verify, workers=args.workers))
    elif args.phase == "evaluate":
        print(
            evaluate(
                args.pilot,
                args.expect_seal,
                args.output,
                verify=args.verify,
                workers=args.workers,
            )
        )
    else:
        retally(args.pilot, args.expect_seal, args.output, args.expect_manifest)
        print(args.expect_manifest)
