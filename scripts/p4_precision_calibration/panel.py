"""Paired prospective comparison of F4 error budgets and local background checks."""

import argparse
from dataclasses import dataclass
import gzip
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
import scipy

from p4_raw_probe import panel as raw
from p4_precision_calibration import sharp, site
from spirallens.core.canonical import canonical_json_bytes

k = raw.k
PLAN = "docs/P4_PRECISION_CALIBRATION_PLAN.md"
PLAN_SHA = "8712a5bd86ead999c00228d0707cd6a0482e25d5d02f10f92c076fec3b33c6b4"
COHORTS = range(14100, 14164)
SIGMAS = (0.0, 1e-5, 2e-5, 4e-5, 6e-5, 8e-5, 1e-4, 1e-3)
MODES = ("nominal", "calibration-offset", "off-follows-offset")
FIXTURES = (
    "double",
    "pair-d080",
    "pair-d120",
    "pair-d160",
    "reverse-d160",
    "zero",
    "dipole",
    "cubic",
)
ROLES = ("ref", "witness", "diagonal", "on", "off")
POLICIES = {"baseline": raw.bounds.moment_bounds, "sharp": sharp.moment_bounds}
DELTA = 0.01 / len(ROLES)


@dataclass
class Measurement:
    values: dict
    bounds: dict
    digest: str
    errors: dict  # synthetic clean comparator, scoring only

    def error_ratio(self, policy, h):
        return float(np.max(self.errors[h] / self.bounds[policy][h]))


def acquire(clean, noise, sigma):
    probes, clean_moments = clean
    observed = probes + sigma * noise
    values = raw.measure(observed)
    budgets = {p: fn(observed, sigma=sigma, delta=DELTA) for p, fn in POLICIES.items()}
    return Measurement(
        values,
        budgets,
        k.HASH(observed),
        {
            h: np.linalg.norm(values[h] - clean_moments[h], axis=1)
            for h in k.spatial.HYPOTHESES
        },
    )


def checks(backgrounds, policy, h):
    ref, witness, diag, off = backgrounds
    reference, wf = [
        k.witness.fit_affine_witness(
            raw.CROSS, channel.values[h], channel.bounds[policy][h]
        )
        for channel in (ref, witness)
    ]
    coeff = np.asarray(reference["coefficients"])
    budget = k.witness.reference_budget(
        coeff,
        wf["coefficients"],
        wf["radii"],
        witness_independent=True,
        witness_id="precision-synthetic-witness",
    )
    external = raw.transfer.check(wf, diag.values[h], diag.bounds[policy][h])
    onsite = site.check(wf, off.values[h], off.bounds[policy][h])
    return coeff, budget, wf, external, onsite


def cohort_rows(cohort):
    noises = {
        role: np.random.default_rng(
            np.random.SeedSequence([20261203, cohort, i])
        ).normal(size=(n, 128, 3))
        for i, (role, n) in enumerate(zip(ROLES, (5, 5, 4, 25, 25), strict=True))
    }
    clean_bgs = {}
    for role, coords in (
        ("ref", raw.CROSS),
        ("witness", raw.CROSS),
        ("diagonal", raw.transfer.COORDS),
        ("off", site.COORDS),
    ):
        for shifted in (False, True):
            probes = raw.parent.predecessor.prior.background_probes(
                coords + (raw.OFFSET if shifted else 0)
            )
            clean_bgs[role, shifted] = (probes, raw.measure(probes))
    fixtures = {}
    for fixture in FIXTURES:
        truth = raw.parent.predecessor.geometry(cohort, fixture)
        fixtures[fixture] = (
            truth,
            raw.parent.predecessor.observe(k.SUPPORT, truth, 0.1),
        )
    rows = []
    for sigma in SIGMAS:
        acquired = {
            (role, shifted): acquire(clean, noises[role], sigma)
            for (role, shifted), clean in clean_bgs.items()
        }
        on = {
            f: acquire(clean, noises["on"], sigma) for f, (_, clean) in fixtures.items()
        }
        for mode in MODES:
            bgs = [
                acquired[
                    r,
                    mode == "off-follows-offset"
                    or (r != "off" and mode == "calibration-offset"),
                ]
                for r in ("ref", "witness", "diagonal", "off")
            ]
            for h in k.spatial.HYPOTHESES:
                for policy in POLICIES:
                    reference, budget, wf, external, onsite = checks(bgs, policy, h)
                    for f, channel in on.items():
                        result = score = {}
                        if external["supported"]:
                            result = k.infer(
                                channel.values[h],
                                reference,
                                budget,
                                channel.bounds[policy][h],
                            )
                            score = raw.parent.score(
                                result,
                                fixtures[f][0],
                                reference,
                                np.asarray(wf["coefficients"]),
                                np.asarray(wf["radii"]),
                                witness_consumed=True,
                            )
                        role_channels = (*bgs[:3], channel, bgs[3])
                        covered = {
                            r: acq.error_ratio(policy, h) <= 1.0
                            for r, acq in zip(ROLES, role_channels, strict=True)
                        }
                        for gate in ("external", "site"):
                            permitted = external["supported"] and (
                                gate == "external" or onsite["supported"]
                            )
                            readout = result if permitted else {}
                            scored = score if permitted else {}
                            rows.append(
                                {
                                    "cohort": cohort,
                                    "sigma": sigma,
                                    "mode": mode,
                                    "fixture": f,
                                    "h": h,
                                    "policy": policy,
                                    "gate": gate,
                                    "external_ok": external["supported"],
                                    "site_ok": onsite["supported"],
                                    "external_seal": external["transfer_seal_sha256"],
                                    "site_seal": onsite["site_seal_sha256"],
                                    "background_hashes": [b.digest for b in bgs[:3]],
                                    "on_hash": channel.digest,
                                    "off_hash": bgs[3].digest,
                                    "status": readout.get(
                                        "status",
                                        "site_transfer_mismatch"
                                        if external["supported"]
                                        else "witness_transfer_mismatch",
                                    ),
                                    "lower": readout.get("separation_lower"),
                                    "upper": readout.get("separation_upper"),
                                    "center_radius": readout.get("center_radius"),
                                    "readout_seal": readout.get("readout_seal_sha256"),
                                    "budget_seal": budget["budget_seal_sha256"],
                                    "center_covered": scored.get("center_covered"),
                                    "separation_covered": scored.get(
                                        "separation_covered"
                                    ),
                                    "roles_covered": covered,
                                    "max_ratio": channel.error_ratio(policy, h),
                                }
                            )
    return rows


def source_lock():
    if raw.parent.sha(raw.ROOT / PLAN) != PLAN_SHA:
        raise ValueError("registered plan hash changed")
    files = {**raw.source_hashes(), PLAN: PLAN_SHA}
    for path in Path(__file__).resolve().parent.glob("*.py"):
        files[str(path.relative_to(raw.ROOT))] = raw.parent.sha(path)
    return files


def publish(path, data, verify):
    if verify:
        if path.read_bytes() != data:
            raise ValueError(f"replay differs at {path.name}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def run(directory, *, verify=False):
    from p4_precision_calibration.analysis import summarize

    sources = source_lock()
    if not verify:
        directory.mkdir(exist_ok=False)
    publish(
        directory / "inputs.json",
        canonical_json_bytes(
            {
                "sources": sources,
                "cohorts": list(COHORTS),
                "environment": [
                    platform.python_version(),
                    np.__version__,
                    scipy.__version__,
                ],
                "noise_model": "known iid Gaussian",
                "scientific_authority": False,
            }
        ),
        verify,
    )
    hashes = {}

    def records():
        for cohort in COHORTS:
            rows = cohort_rows(cohort)
            if len(rows) != 1536:
                raise ValueError("cohort incomplete")
            payload = canonical_json_bytes(k.json_values(rows))
            name = f"cohort-{cohort}.json.gz"
            hashes[name] = hashlib.sha256(payload).hexdigest()
            publish(
                directory / name,
                gzip.compress(payload, compresslevel=3, mtime=0),
                verify,
            )
            yield from rows

    summary = summarize(records())
    if len(hashes) != len(COHORTS) or sources != source_lock():
        raise ValueError("incomplete campaign or source changed")
    summary_bytes = canonical_json_bytes(k.json_values(summary))
    publish(directory / "summary.json", summary_bytes, verify)
    manifest = {
        "cohorts": len(hashes),
        "rows": len(hashes) * 1536,
        "uncompressed_block_sha256": hashes,
        "inputs_sha256": raw.parent.sha(directory / "inputs.json"),
        "summary_sha256": hashlib.sha256(summary_bytes).hexdigest(),
    }
    publish(directory / "manifest.json", canonical_json_bytes(manifest), verify)
    if {p.name for p in directory.iterdir()} != {
        *hashes,
        "inputs.json",
        "summary.json",
        "manifest.json",
    }:
        raise ValueError("unexpected output entries")
    return manifest["summary_sha256"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            {
                "summary_sha256": run(
                    args.output or args.verify, verify=args.verify is not None
                )
            }
        )
    )
