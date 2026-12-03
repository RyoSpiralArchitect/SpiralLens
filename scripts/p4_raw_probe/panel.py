"""Registered synthetic raw-probe panel. Run with PYTHONPATH=src:scripts."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import tempfile

import numpy as np
import scipy

from p4_raw_probe import bounds, transfer
import run_p4_bounded_observation_v0_1 as parent
from spirallens.core.canonical import canonical_json_bytes

k = parent.kernel
ROOT = parent.ROOT
PLAN = "docs/P4_RAW_PROBE_PLAN.md"
PLAN_SHA = "f62a411dc298e1a8d09fc3578653f99db004db479bea9226962160f87b6b082d"
SIGMAS = (0.0, 1e-9, 1e-7, 1e-5, 1e-4, 1e-3)
MODES = ("nominal", "witness-offset", "shared-offset")
FIXTURES = (
    "double",
    "pair-d080",
    "pair-d160",
    "reverse-d160",
    "zero",
    "dipole",
    "cubic",
)
COHORTS = range(12000, 12032)
DELTA = 0.01 / 4
CROSS = k.witness.witness_stencil(1.0)
OFFSET = np.array([np.cos(np.pi / 7), np.sin(np.pi / 7)]) * 5e-4


def measure(probes):
    frames = np.broadcast_to(k.spatial.FRAME, (len(probes), 3, 2))
    return k.spatial.DenseMomentAdapter().moments(frames, probes)


def acquisition(clean, noise, sigma):
    observed = clean + sigma * noise
    moments = measure(observed)
    limits = bounds.moment_bounds(observed, sigma=sigma, delta=DELTA)
    return moments, limits, k.HASH(observed)


def background_parts(mode, sources, noises, sigma):
    acquired = []
    receipts = []
    for role in range(3):
        shifted = mode == "shared-offset" or (mode == "witness-offset" and role == 1)
        clean = sources[role, shifted]
        moment, limit, digest = acquisition(clean, noises[role], sigma)
        acquired.append((moment, limit))
        receipts.append(digest)
    checks = {}
    for h in k.spatial.HYPOTHESES:
        fits = [
            k.witness.fit_affine_witness(CROSS, m[h], b[h]) for m, b in acquired[:2]
        ]
        reference = np.asarray(fits[0]["coefficients"])
        wf = fits[1]
        budget = k.witness.reference_budget(
            reference,
            wf["coefficients"],
            wf["radii"],
            witness_independent=True,
            witness_id="synthetic-raw-witness",
        )
        check = transfer.check(wf, acquired[2][0][h], acquired[2][1][h])
        checks[h] = (reference, budget, check, wf)
    return checks, receipts


def cohort_rows(cohort):
    """One independent geometry/noise block, with matched stress and noise levels."""
    noises = [
        np.random.default_rng(np.random.SeedSequence([20261202, cohort, role])).normal(
            size=(count, 128, 3)
        )
        for role, count in enumerate((5, 5, 4, 25))
    ]
    sources = {
        (i, shifted): parent.predecessor.prior.background_probes(
            coords + (OFFSET if shifted else 0)
        )
        for i, coords in enumerate((CROSS, CROSS, transfer.COORDS))
        for shifted in (False, True)
    }
    fixtures = {}
    for name in FIXTURES:
        truth = parent.predecessor.geometry(cohort, name)
        clean, clean_moments = parent.predecessor.observe(k.SUPPORT, truth, 0.10)
        fixtures[name] = truth, clean, clean_moments
    rows = []
    for sigma in SIGMAS:
        backgrounds = {
            mode: background_parts(mode, sources, noises, sigma) for mode in MODES
        }
        for name, (truth, clean, clean_moments) in fixtures.items():
            moments, limits, observation_hash = acquisition(clean, noises[3], sigma)
            for mode, (checks, receipts) in backgrounds.items():
                for h, (reference, budget, check, wf) in checks.items():
                    passed = check["supported"]
                    result = None
                    if passed:
                        result = k.infer(moments[h], reference, budget, limits[h])
                    scored = (
                        parent.score(
                            result,
                            truth,
                            reference,
                            np.asarray(wf["coefficients"]),
                            np.asarray(wf["radii"]),
                            witness_consumed=True,
                        )
                        if passed
                        else {}
                    )
                    errors = np.linalg.norm(moments[h] - clean_moments[h], axis=1)
                    readout = result or {}
                    rows.append(
                        {
                            "cohort": cohort,
                            "sigma": sigma,
                            "mode": mode,
                            "fixture": name,
                            "hypothesis": h,
                            "status": readout.get(
                                "status", "witness_transfer_mismatch"
                            ),
                            "transfer_passed": passed,
                            "transfer_seal": check["transfer_seal_sha256"],
                            "background_probe_sha256": receipts,
                            "evaluation_sha256": observation_hash,
                            "budget_seal": budget["budget_seal_sha256"],
                            "readout_seal": readout.get("readout_seal_sha256"),
                            "center_covered": scored.get("center_covered"),
                            "separation_covered": scored.get("separation_covered"),
                            "witness_rows_cover_subject_background": bool(
                                np.all(
                                    np.linalg.norm(
                                        np.asarray(wf["coefficients"])
                                        - k.spatial.IDEAL,
                                        axis=1,
                                    )
                                    <= np.asarray(wf["radii"])
                                )
                            ),
                            "center_radius": readout.get("center_radius"),
                            "separation_lower": readout.get("separation_lower"),
                            "separation_upper": readout.get("separation_upper"),
                            "max_moment_error": float(errors.max()),
                            "max_moment_radius": float(limits[h].max()),
                            "max_error_radius_ratio": float((errors / limits[h]).max()),
                            "all_moment_errors_covered": bool(
                                np.all(errors <= limits[h])
                            ),
                        }
                    )
    return rows


def summarize(rows):
    groups = defaultdict(list)
    transfer_groups = defaultdict(dict)
    for row in rows:
        transfers = transfer_groups[row["sigma"], row["mode"], row["hypothesis"]]
        entry = (row["transfer_seal"], row["transfer_passed"])
        if transfers.setdefault(row["cohort"], entry) != entry:
            raise ValueError(
                "one background acquisition has inconsistent transfer outcomes"
            )
        groups[(row["sigma"], row["mode"], row["fixture"], row["hypothesis"])].append(
            row
        )
    cells = []
    for (sigma, mode, fixture, h), group in sorted(groups.items()):
        statuses = defaultdict(int)
        for r in group:
            statuses[r["status"]] += 1
        cells.append(
            {
                "sigma": sigma,
                "mode": mode,
                "fixture": fixture,
                "hypothesis": h,
                "cohorts": len(group),
                "statuses": dict(statuses),
                "ranges": sum(r["center_covered"] is not None for r in group),
                "center_misses": sum(r["center_covered"] is False for r in group),
                "separation_misses": sum(
                    r["separation_covered"] is False for r in group
                ),
                "max_error_radius_ratio": max(
                    r["max_error_radius_ratio"] for r in group
                ),
            }
        )
    transfer_cells = [
        {
            "sigma": sigma,
            "mode": mode,
            "hypothesis": h,
            "cohorts": len(transfers),
            "passed": sum(entry[1] for entry in transfers.values()),
        }
        for (sigma, mode, h), transfers in sorted(transfer_groups.items())
    ]
    return {"cells": cells, "transfer_cells": transfer_cells, "paired_rows": len(rows)}


def source_hashes():
    files = {**parent.source_lock(), PLAN: parent.sha(ROOT / PLAN)}
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        files[str(path.relative_to(ROOT))] = parent.sha(path)
    if files[PLAN] != PLAN_SHA:
        raise ValueError("registered specification changed")
    return files


def run(journal=None):
    sources = source_hashes()
    rows = []
    for cohort in COHORTS:
        block = cohort_rows(cohort)
        rows.extend(block)
        if journal:
            journal.write(
                json.dumps(
                    {"cohort": cohort, "completed": len(block), "seal": k.SEAL(block)}
                )
                + "\n"
            )
            journal.flush()
    if len(rows) != 8064 or sources != source_hashes():
        raise ValueError("source or panel size changed during run")
    return {
        "schema": "p4-raw-probe-panel-v1",
        "sources": sources,
        "rows": rows,
        "summary": summarize(rows),
        "scientific_authority": False,
        "environment": [platform.python_version(), np.__version__, scipy.__version__],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError(args.output)
    if args.verify:
        payload = canonical_json_bytes(k.json_values(run()))
        if args.verify.read_bytes() != payload:
            raise ValueError("source, environment or observation replay differs")
    else:
        with args.output.with_suffix(".attempt.jsonl").open("x") as journal:
            journal.write(json.dumps({"started": True, "plan": PLAN_SHA}) + "\n")
            journal.flush()
            try:
                payload = canonical_json_bytes(k.json_values(run(journal)))
                with tempfile.NamedTemporaryFile(dir=args.output.parent) as temp:
                    temp.write(payload)
                    temp.flush()
                    os.link(temp.name, args.output)
                journal.write(
                    json.dumps(
                        {"completed": True, "sha256": sha256(payload).hexdigest()}
                    )
                    + "\n"
                )
            except Exception as exc:
                journal.write(
                    json.dumps({"failed": type(exc).__name__, "detail": str(exc)})
                    + "\n"
                )
                raise
    print(
        json.dumps(
            {
                "rows": 8064,
                "cohorts": len(COHORTS),
                "sha256": sha256(payload).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    main()
