"""Seal all predictions first. Evaluate only against the supplied immutable seal."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
from io import BytesIO
import json
from math import isclose
from pathlib import Path
import sys

import numpy as np

from p4_blind_forecast import panel as archive
from p4_direction_projection.panel import PILOT, _publish
from p4_zero_survival import panel as previous

from . import acquire as acq, analysis

PLAN = "docs/P4_ZERO_PERSISTENCE_PLAN.md"
PLAN_SHA = "c880e32f0e7905f6f434c775312fd2566d62b47e6cc1359bae3189588c2fa6d9"
COHORTS = tuple(range(22100, 23124))
SHARDS = ("first.jsonl.gz", "last.jsonl.gz")
EVALUATION = (*SHARDS, "summary.json", "manifest.json")
SCHEMA = "p4.zero-persistence"
GRID = tuple((j, r) for j in acq.SLOTS for r in acq.RADII)


def inputs():
    if archive.digest((archive.ROOT / PLAN).read_bytes()) != PLAN_SHA:
        raise ValueError("zero persistence plan changed")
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
        arms=["base", *analysis.PAIRINGS],
        predictor="both4-fixed-before-offset-and-separate-zero-screen",
        offset_namespace=acq.NAMESPACE,
        radii_micro=list(acq.RADII),
        slots=list(acq.SLOTS),
        channels_shifted=["ref", "witness", "diagonal", "off"],
    )
    return lock


def _grid(items):
    if (
        any(type(i[k]) is not int for i in items for k in ("slot", "micro"))
        or tuple((item["slot"], item["micro"]) for item in items) != GRID
    ):
        raise ValueError("incomplete or reordered displacement grid")


def _pair_hashes(group):
    return {
        h
        for s in group["subjects"]
        for hashes in s["receipt"]["raw_sha256"].values()
        for h in hashes
    } | {h for s in group["subjects"] for h in s["receipt"]["used_sha256"].values()}


def validate_table(table):
    parent = acq.parent
    wanted = {
        parent.token(c, "zero"): sorted(parent.token(c, f) for f in parent.FIXTURES)
        for c in COHORTS
    }
    if [g["key"] for g in table] != sorted(wanted):
        raise ValueError("incorrect blank ownership")
    for g in table:
        subjects = g["subjects"]
        if [s["token"] for s in subjects] != wanted[g["key"]]:
            raise ValueError("subject binding changed")
        _grid(g["blanks"])
        prior = _pair_hashes(g)
        ons = {}
        channels = [set(), set()]
        for item in g["blanks"]:
            blank = item["blank"]
            hashes = blank["receipt"]["observed_sha256"]
            if (
                set(hashes) != set(acq.ROLES)
                or len(set(hashes.values())) != 5
                or prior.intersection(hashes.values())
                or hashes["on"] != ons.setdefault(item["slot"], hashes["on"])
            ):
                raise ValueError("invalid blank channels")
            channels[item["slot"]].update(hashes.values())
            if blank["measured"]["status"] != blank["receipt"]["status"]:
                raise ValueError("inconsistent blank readout")
            for side in acq.SIDES:
                label = blank[side]["label"]
                signs = [s[side]["robust"] for s in subjects]
                if (
                    label not in acq.forecast.ZERO_LABELS
                    or set(signs) - set(analysis.screen.SIGNS)
                    or item["screened"][side]
                    != (signs if label == "survive" else ["abstain"] * len(signs))
                ):
                    raise ValueError("invalid signed screen")
        if channels[0] & channels[1]:
            raise ValueError("blank noise reused across slots")


def _map(fn, ids, workers):
    if workers == 1:
        yield from map(fn, ids)
    else:
        # map preserves cohort order; seeds and archive bytes are worker-independent.
        with ProcessPoolExecutor(max_workers=workers) as pool:
            yield from pool.map(fn, ids, chunksize=4)


def dimensions():
    n = len(COHORTS)
    return {
        "cohorts": n,
        "subjects": 4 * n,
        "signed_base": 8 * n,
        "signed_zeros": 2 * n * len(GRID),
        "signed_screened": 8 * n * len(GRID),
    }


def _seal(lock, data):
    return archive.canonical(
        {
            "schema": SCHEMA + ".pilot.v1",
            **dimensions(),
            "inputs_sha256": archive.digest(lock),
            "forecasts_sha256": archive.digest(data),
        }
    )


def seal_pilots(folder, *, verify=False, workers=1):
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    lock = archive.canonical(inputs())
    table = sorted(_map(acq.cohort_pilot, COHORTS, workers), key=lambda g: g["key"])
    validate_table(table)
    data = archive.packed(table)
    if archive.canonical(inputs()) != lock:
        raise ValueError("inputs changed during pilot")
    return _publish(folder, PILOT, (lock, data, _seal(lock, data)), verify)


def read_seal(folder, expected, *, live):
    archive.members(folder, PILOT)
    lock, data, stamp = ((folder / f).read_bytes() for f in PILOT)
    if archive.digest(stamp) != expected or stamp != _seal(lock, data):
        raise ValueError("wrong seal or altered forecasts")
    if live and archive.canonical(inputs()) != lock:
        raise ValueError("live input mismatch")
    table = archive.unpack(data)
    validate_table(table)
    groups = {g["key"]: g for g in table}
    return [groups[acq.parent.token(c, "zero")] for c in COHORTS]


def _evaluation_line(c):
    return archive.canonical(acq.cohort_evaluation(c)) + b"\n"


def _collect(ids, workers):
    buffer = BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=3, mtime=0) as z:
        for i, line in enumerate(_map(_evaluation_line, ids, workers), 1):
            z.write(line)
            if i % 128 == 0:
                print(f"Through cohort {ids[i - 1]}", file=sys.stderr, flush=True)
    return buffer.getvalue()


def _halves():
    half = len(COHORTS) // 2
    return COHORTS[:half], COHORTS[half:]


def _manifest(expected, data, summary):
    return archive.canonical(
        {
            "schema": SCHEMA + ".evaluation.v1",
            "cohorts": len(COHORTS),
            "rows": len(COHORTS) * len(GRID) * 12,
            "pilot_seal_sha256": expected,
            "shards_sha256": {
                k: archive.digest(v) for k, v in zip(SHARDS, data, strict=True)
            },
            "summary_sha256": archive.digest(summary),
        }
    )


def _check_block(c, group, block, levels):
    if block["cohort"] != c:
        raise ValueError("wrong cohort in shard")
    _grid(block["cells"])
    pilot = _pair_hashes(group) | {
        h
        for p in group["blanks"]
        for h in p["blank"]["receipt"]["observed_sha256"].values()
    }
    ons, angles, seen = {}, set(), [set(), set()]
    for p, cell in zip(group["blanks"], block["cells"], strict=True):
        j, r = cell["slot"], cell["micro"]
        d = cell["offset"]
        if (
            not isclose(abs(complex(*d)), r * 1e-6, rel_tol=0, abs_tol=1e-18)
            or acq.parent.k.HASH(np.asarray(d, dtype=float)) != p["offset_hash"]
        ):
            raise ValueError("displacement differs from blank acquisition")
        rows = cell["rows"]
        archive.validate_block(c, rows)
        by_state = {}
        for row in rows:
            bg = (*row["background_hashes"], row["off_hash"])
            if len(set(bg)) != 4 or by_state.setdefault(row["state"], bg) != bg:
                raise ValueError("invalid shared background")
            if ons.setdefault((j, row["fixture"]), row["on_hash"]) != row["on_hash"]:
                raise ValueError("on channel moved with the background")
            angles.add(row["theta"])
            seen[j].update((*bg, row["on_hash"]))
        levels[r][2 * c + j] = rows
    if len(angles) != 1 or seen[0] & seen[1] or any(pilot & h for h in seen):
        raise ValueError("changed geometry or reused measurement across stages/slots")


def _tally(groups, shards):
    levels = {r: {} for r in acq.RADII}
    index = 0
    for ids, data in zip(_halves(), shards, strict=True):
        with gzip.GzipFile(fileobj=BytesIO(data), mode="rb") as stream:
            for c, line in zip(ids, stream, strict=True):
                _check_block(c, groups[index], json.loads(line), levels)
                index += 1
    return archive.canonical(analysis.summarize(groups, COHORTS, levels))


def evaluate(pilot, expected, folder, *, verify=False, workers=1):
    groups = read_seal(pilot, expected, live=True)
    if not verify:
        folder.mkdir(parents=True, exist_ok=False)
    shards = tuple(_collect(ids, workers) for ids in _halves())
    summary = _tally(groups, shards)
    read_seal(pilot, expected, live=True)
    return _publish(
        folder,
        EVALUATION,
        (*shards, summary, _manifest(expected, shards, summary)),
        verify,
    )


def retally(pilot, expected, folder, manifest_digest):
    groups = read_seal(pilot, expected, live=False)
    archive.members(folder, EVALUATION)
    *shards, summary, manifest = ((folder / f).read_bytes() for f in EVALUATION)
    if (
        archive.digest(manifest) != manifest_digest
        or _manifest(expected, shards, summary) != manifest
    ):
        raise ValueError("altered evaluation manifest or evidence")
    if _tally(groups, shards) != summary:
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
