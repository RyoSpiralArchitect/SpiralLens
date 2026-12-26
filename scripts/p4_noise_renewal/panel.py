"""Seal a common through-36 history before acquiring either 48 continuation."""

import argparse
import gzip
from io import BytesIO
import json
from math import isclose, isfinite
from pathlib import Path
import sys

from p4_blind_forecast import panel as archive
from p4_direction_projection.panel import PILOT, EVALUATION, _publish
from p4_zero_persistence import panel as previous
from p4_transfer_frontier import analysis as reader

from . import acquire as acq, analysis

PLAN = "docs/P4_NOISE_RENEWAL_PLAN.md"
PLAN_SHA = "2fde939a09a0d1e0990b3fdd8d18456657d827ea4f0392ab4260b1472b1eb367"
COHORTS = tuple(range(24100, 28196))
SCHEMA = "p4.noise-renewal"


def inputs():
    if archive.digest((archive.ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("noise renewal plan changed")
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
    for k in ("pair_pilot", "repeat_namespace", "extra_raw_replicates", "repeat_roles"):
        del lock[k]
    del lock["stage"]["pilot"]
    lock["stage"]["fresh"] = acq.FRESH_STAGE
    lock.update(
        schema=SCHEMA + ".inputs.v1",
        cohorts=list(COHORTS),
        arms=list(acq.ARMS),
        slots=[0],
        roles=list(acq.ROLES),
        predictor="signed-measured-zero-at-36-on-never-split-paths",
        secondary="nominal-blank-forecast-at-36",
        fresh_namespace=acq.parent.NAMESPACE,
        endpoint_micro=48,
        prefix_micro=list(acq.RADII),
    )
    return lock


def _check_noise(*streams):
    hashes = {v for stream in streams for v in stream.values()}
    if any(set(s) != set(acq.ROLES) for s in streams) or len(hashes) != 5 * len(
        streams
    ):
        raise ValueError("missing or reused role noise")


def _offset(cell, unit, r):
    if (
        type(cell["micro"]) is not int
        or cell["micro"] != r
        or not isclose(
            abs(complex(*cell["offset"]) - r * 1e-6 * unit), 0, abs_tol=1e-18
        )
    ):
        raise ValueError("changed displacement or radius")


def _controls(record):
    ext, site = record["external_ok"], record["site_ok"]
    one, z, low = record["single"], record["zero"], record["lower"]
    veto = reader.EXTERNAL_VETO if not ext else reader.SITE_VETO if not site else None
    if (
        type(ext) is not bool
        or type(site) is not bool
        or (veto and (one != veto or z != veto))
        or (not veto and (one not in reader.OUTCOMES or z not in reader.OUTCOMES))
    ):
        raise ValueError("invalid signed transfer")
    if one in (reader.ONE, reader.TWO):
        if (
            type(low) not in (int, float)
            or not isfinite(low)
            or low < 0
            or (low > 0) != (one == reader.TWO)
        ):
            raise ValueError("inconsistent historical single")
    elif low is not None:
        raise ValueError("unavailable historical single carries interval")


def validate_prefix(c, p):
    history = p["history"]
    unit = complex(*history[-1]["offset"]) / 36e-6
    if (
        type(p["cohort"]) is not int
        or p["cohort"] != c
        or not isclose(abs(unit), 1, rel_tol=0, abs_tol=1e-14)
        or set(p["on"]) != set(acq.FIXTURES)
        or not isfinite(p["theta"])
    ):
        raise ValueError("wrong cohort, geometry or offset")
    _check_noise(p["noise"], p["blank_noise"])
    for r, cell in zip(acq.RADII, history, strict=True):
        _offset(cell, unit, r)
        if set(cell["states"]) != set(acq.STATES):
            raise ValueError("missing command")
        for record in cell["states"].values():
            _controls(record)
    if p["groups"] != {s: acq.membership(history, s) for s in acq.SIDES}:
        raise ValueError("altered history or grouping")
    pilot = p["pilot"]
    if pilot["receipt"]["status"] != pilot["measured"]["status"] or any(
        pilot[s]["label"] not in acq.parent.forecast.ZERO_LABELS for s in acq.SIDES
    ):
        raise ValueError("invalid nominal forecast")


def validate_endpoint(p, e):
    unit = complex(*p["history"][-1]["offset"]) / 36e-6
    _offset(e, unit, 48)
    arms = e["arms"]
    if (
        type(e["cohort"]) is not int
        or e["cohort"] != p["cohort"]
        or set(arms) != set(acq.ARMS)
        or arms["shared"]["noise"] != p["noise"]
    ):
        raise ValueError("unpaired cohort or shared noise")
    _check_noise(p["noise"], p["blank_noise"], arms["fresh"]["noise"])
    seen = set(p["pilot"]["receipt"]["observed_sha256"].values())
    for arm in acq.ARMS:
        rows = arms[arm]["rows"]
        archive.validate_block(p["cohort"], rows)
        ons, bgs = {}, {}
        for row in rows:
            cmd = acq.RAW.command(row["state"])
            if (
                not isclose(abs(complex(row["bx"], row["by"]) - cmd), 0, abs_tol=1e-18)
                or row["theta"] != p["theta"]
            ):
                raise ValueError("changed command or geometry")
            bg = (*row["background_hashes"], row["off_hash"])
            if (
                len(set(bg)) != 4
                or bgs.setdefault(row["state"], bg) != bg
                or ons.setdefault(row["fixture"], row["on_hash"]) != row["on_hash"]
            ):
                raise ValueError("inconsistent shared acquisition")
        channels = set(ons.values()) | {h for v in bgs.values() for h in v}
        if (arm == "shared" and ons != p["on"]) or seen.intersection(channels):
            raise ValueError("changed subject or cross-stage reuse")
        seen.update(channels)


def _prefix_line(c):
    p = acq.prefix(c)
    validate_prefix(c, p)
    return archive.canonical(p) + b"\n"


def _endpoint_line(c):
    return archive.canonical(acq.endpoint(c)) + b"\n"


def _collect(fn, workers):
    buf = BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=3, mtime=0) as stream:
        for i, line in enumerate(previous._map(fn, COHORTS, workers), 1):
            stream.write(line)
            if i % 512 == 0:
                print(f"Collected {i}/{len(COHORTS)}", file=sys.stderr, flush=True)
    return buf.getvalue()


def _seal(lock, data):
    return archive.canonical(
        {
            "schema": SCHEMA + ".pilot.v1",
            "cohorts": len(COHORTS),
            "prefix_rows": len(COHORTS) * len(acq.RADII) * 12,
            "signed_groups": 2 * len(COHORTS),
            "inputs_sha256": archive.digest(lock),
            "forecasts_sha256": archive.digest(data),
        }
    )


def seal_pilots(folder, *, verify=False, workers=1):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = archive.canonical(inputs())
    data = _collect(_prefix_line, workers)
    if archive.canonical(inputs()) != lock:
        raise ValueError("inputs changed during prefix")
    return _publish(folder, PILOT, (lock, data, _seal(lock, data)), verify)


def read_seal(folder, expected, *, live):
    archive.members(folder, PILOT)
    lock, data, stamp = ((folder / name).read_bytes() for name in PILOT)
    if archive.digest(stamp) != expected or stamp != _seal(lock, data):
        raise ValueError("wrong seal or altered prefix")
    if live and lock != archive.canonical(inputs()):
        raise ValueError("live input mismatch")
    prefix = archive.unpack(data)
    for c, p in zip(COHORTS, prefix, strict=True):
        validate_prefix(c, p)
    return prefix


def _manifest(expected, data, summary):
    return archive.canonical(
        {
            "schema": SCHEMA + ".evaluation.v1",
            "pilot_seal_sha256": expected,
            "cohorts": len(COHORTS),
            "rows": len(COHORTS) * 24,
            "cohorts_sha256": archive.digest(data),
            "summary_sha256": archive.digest(summary),
        }
    )


def _tally(prefix, data):
    def validated():
        with gzip.GzipFile(fileobj=BytesIO(data), mode="rb") as stream:
            for p, line in zip(prefix, stream, strict=True):
                e = json.loads(line)
                validate_endpoint(p, e)
                yield e

    return archive.canonical(analysis.summarize(prefix, validated()))


def evaluate(pilot, expected, folder, *, verify=False, workers=1):
    prefix = read_seal(pilot, expected, live=True)
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    data = _collect(_endpoint_line, workers)
    summary = _tally(prefix, data)
    read_seal(pilot, expected, live=True)
    return _publish(
        folder, EVALUATION, (data, summary, _manifest(expected, data, summary)), verify
    )


def retally(pilot, expected, folder, manifest_digest):
    prefix = read_seal(pilot, expected, live=False)
    archive.members(folder, EVALUATION)
    data, summary, stamp = ((folder / name).read_bytes() for name in EVALUATION)
    if archive.digest(stamp) != manifest_digest or stamp != _manifest(
        expected, data, summary
    ):
        raise ValueError("altered evaluation manifest or evidence")
    if _tally(prefix, data) != summary:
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
