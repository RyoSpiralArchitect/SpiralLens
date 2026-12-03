"""Generate a source-bound campaign; verification never writes to the target."""

import argparse
import gzip
import hashlib
from pathlib import Path
import platform

import numpy as np
import scipy

from p4_transfer_frontier import panel as parent
from .acquire import AMPLITUDE, FIXTURES, SIGMA, STATES, cohort_rows
from .analysis import summarize

PLAN = "docs/P4_ORIENTATION_PLAN.md"
PLAN_SHA = "2860bbfd8d7fbe305540b70012e32c6cb9f2df42608f47eb6bceee8768d880c2"
COHORTS = tuple(range(16100, 16164))


def sources():
    sha = parent.prior.raw.parent.sha
    root = parent.prior.raw.ROOT
    if sha(root / PLAN) != PLAN_SHA:
        raise ValueError("orientation registration changed")
    return {
        **parent.sources(),
        PLAN: PLAN_SHA,
        **{
            str(p.relative_to(root)): sha(p)
            for p in sorted(Path(__file__).resolve().parent.glob("*.py"))
        },
    }


def run(directory, *, verify=False):
    lock = sources()
    if not verify:
        directory.mkdir(exist_ok=False)
    hashes = {}

    def emit(name, data):
        parent.prior.publish(directory / name, data, verify)
        hashes[name] = hashlib.sha256(data).hexdigest()

    emit(
        "inputs.json",
        parent.canonical(
            {
                "cohorts": list(COHORTS),
                "states": list(STATES),
                "fixtures": list(FIXTURES),
                "sigma": SIGMA,
                "amplitude": AMPLITUDE,
                "sources": lock,
                "environment": [
                    platform.python_version(),
                    np.__version__,
                    scipy.__version__,
                ],
                "scientific_authority": False,
            }
        ),
    )
    # A line is a complete cohort, not an independent fixture. Keep the same
    # compact raw records in the repository so analysis does not require regeneration.
    blocks = []
    block_hashes = {}
    rows = []
    for cohort in COHORTS:
        rr = cohort_rows(cohort)
        if len(rr) != len(STATES) * len(FIXTURES) or any(
            r["cohort"] != cohort for r in rr
        ):
            raise ValueError("incomplete or misbound cohort block")
        block = parent.canonical(rr)
        block_hashes[str(cohort)] = hashlib.sha256(block).hexdigest()
        blocks.append(block)
        rows.extend(rr)
    summary = summarize(rows, cohorts=COHORTS)
    if sources() != lock:
        raise ValueError("source changed during acquisition")
    emit(
        "cohorts.jsonl.gz",
        gzip.compress(b"\n".join(blocks) + b"\n", compresslevel=3, mtime=0),
    )
    emit("summary.json", parent.canonical(summary))
    manifest = parent.canonical(
        {
            "rows": len(rows),
            "cohorts": len(COHORTS),
            "file_sha256": hashes,
            "uncompressed_cohort_sha256": block_hashes,
        }
    )
    parent.prior.publish(directory / "manifest.json", manifest, verify)
    if {p.name for p in directory.iterdir()} != {*hashes, "manifest.json"}:
        raise ValueError("unexpected campaign members")
    return hashlib.sha256(manifest).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    print(run(args.output or args.verify, verify=args.verify is not None))
