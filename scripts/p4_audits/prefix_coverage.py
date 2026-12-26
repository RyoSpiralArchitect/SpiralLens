"""Post-seal coverage supplement. Replay through 36 only; require every cell digest."""

import argparse
import gzip
from io import BytesIO
import sys

from p4_noise_renewal import panel

acq, archive = panel.acq, panel.archive
BASE = archive.ROOT / "docs/data/p4_noise_renewal"
SEAL = "001520492aa30daa7e998923a47913b0ec990b4e6d275fbd70ad45fef8470b80"
FILE = "prefix_coverage.jsonl.gz"
KEYS = (
    "state",
    "fixture",
    "status",
    "lower",
    "upper",
    "center_radius",
    "center_covered",
    "separation_covered",
)


def replay(c):
    geometry = acq._geometry(c)
    offsets = acq.parent.displacements(c, 0)
    noise = acq.parent.noises(c, 0, 1)
    on = acq._channels(geometry, noise)
    cells = []
    for r in acq.RADII:
        rows = acq.parent._evaluation_rows(c, offsets[r], noise, geometry, on)
        archive.validate_block(c, rows)
        cells.append(
            {
                "micro": r,
                "rows_sha256": archive.digest(archive.canonical(rows)),
                "coverage": [{k: row[k] for k in KEYS} for row in rows],
            }
        )
    return {"cohort": c, "cells": cells}


def check(prefix, record):
    if record["cohort"] != prefix["cohort"]:
        raise ValueError("changed coverage cohort")
    for h, cell in zip(prefix["history"], record["cells"], strict=True):
        if (cell["micro"], cell["rows_sha256"]) != (h["micro"], h["rows_sha256"]):
            raise ValueError("not the sealed prefix cell")


def run(workers, *, verify):
    prefix = panel.read_seal(BASE / "pilot", SEAL, live=True)
    buf = BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=3, mtime=0) as out:
        for i, (p, record) in enumerate(
            zip(
                prefix, panel.previous._map(replay, panel.COHORTS, workers), strict=True
            ),
            1,
        ):
            check(p, record)
            out.write(archive.canonical(record) + b"\n")
            if i % 512 == 0:
                print(f"Matched {i} prefixes", file=sys.stderr, flush=True)
    panel.read_seal(BASE / "pilot", SEAL, live=True)
    data = buf.getvalue()
    archive.publish(BASE / FILE, data, verify)
    return archive.digest(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    parser.add_argument("--verify", action="store_true")
    print(run(**vars(parser.parse_args())))
