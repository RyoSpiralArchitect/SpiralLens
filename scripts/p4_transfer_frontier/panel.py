"""Generate or exactly replay the registered F4 transfer frontier."""

import argparse
import csv
import gzip
import hashlib
import io
import platform
from pathlib import Path

import numpy as np
import scipy

from p4_precision_calibration import panel as prior
from spirallens.core.canonical import canonical_json_bytes

from .acquire import FIXTURES, SIGMAS, STATES, cohort_rows
from .analysis import summarize

PLAN = "docs/P4_TRANSFER_FRONTIER_PLAN.md"
PLAN_SHA = "8bb0a7117e5fde12b96418abda44f7dbbd67a7472842a26d324507f88d9154a4"
COHORTS = tuple(range(15100, 15164))


def sources():
    sha = prior.raw.parent.sha
    root = prior.raw.ROOT
    if sha(root / PLAN) != PLAN_SHA:
        raise ValueError("registered frontier plan changed")
    return {
        **prior.source_lock(),
        PLAN: PLAN_SHA,
        **{
            str(path.relative_to(root)): sha(path)
            for path in sorted(Path(__file__).resolve().parent.glob("*.py"))
        },
    }


def canonical(data):
    return canonical_json_bytes(prior.k.json_values(data))


def export_cells(cells):
    """A plain CSV with the complete registered grid for independent inspection."""
    fields = (
        "sigma",
        "amp",
        "follow",
        "cohorts",
        "external_pass",
        "site_pass",
        "admitted",
        "withheld",
        "forward_two",
        "reverse_two",
        "single_false_splits",
        "single_retains_one",
        "zero_retained",
        "joint_forward",
        "joint_reverse",
    )
    out = io.StringIO(newline="")
    writer = csv.DictWriter(
        out, fieldnames=fields, lineterminator="\n", extrasaction="ignore"
    )
    writer.writeheader()
    writer.writerows(cells)
    return out.getvalue().encode("utf-8")


def run(directory, *, verify=False):
    lock = sources()
    if not verify:
        directory.mkdir(exist_ok=False)
    files = {}

    def emit(name, payload):
        prior.publish(directory / name, payload, verify)
        files[name] = hashlib.sha256(payload).hexdigest()

    emit(
        "inputs.json",
        canonical(
            {
                "sources": lock,
                "cohorts": list(COHORTS),
                "sigma": list(SIGMAS),
                "states_amp_follow_ticks": [list(state) for state in STATES],
                "fixtures": list(FIXTURES),
                "environment": [
                    platform.python_version(),
                    np.__version__,
                    scipy.__version__,
                ],
                "noise_model": "known iid Gaussian",
                "scientific_authority": False,
            }
        ),
    )
    per_block = len(SIGMAS) * len(STATES) * len(FIXTURES)
    block_hashes = {}

    def records():
        for cohort in COHORTS:
            rows = cohort_rows(cohort)
            if len(rows) != per_block or any(r["cohort"] != cohort for r in rows):
                raise ValueError("misbound or incomplete cohort block")
            payload = canonical(rows)
            name = f"cohort-{cohort}.json.gz"
            block_hashes[name] = hashlib.sha256(payload).hexdigest()
            emit(name, gzip.compress(payload, compresslevel=3, mtime=0))
            yield from rows

    summary = summarize(records(), cohorts=COHORTS)
    if summary["row_count"] != per_block * len(COHORTS) or sources() != lock:
        raise ValueError("incomplete run or sources changed")
    emit("summary.json", canonical(summary))
    emit("cells.csv", export_cells(summary["cells"]))
    manifest = canonical(
        {
            "rows": summary["row_count"],
            "cohorts": len(COHORTS),
            "file_sha256": files,
            "uncompressed_block_sha256": block_hashes,
        }
    )
    prior.publish(directory / "manifest.json", manifest, verify)
    if {path.name for path in directory.iterdir()} != {*files, "manifest.json"}:
        raise ValueError("unexpected campaign files")
    return hashlib.sha256(manifest).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    print(run(args.output or args.verify, verify=args.verify is not None))
