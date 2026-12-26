"""Exploratory only: cross archived 48 blanks without changing any readout.

The target arm supplies all three nonzero fixtures. Only the blank decision
is swapped. A crossed blank also changes its background measurements; this
is NOT an intervention on any single channel. No forecast or adoption test.
"""

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "docs/data/p4_noise_renewal"
PREFIX_SHA = "c63eb12232d49454bd1d2b3e71de02c4b8aef7b992542860d59c8b89c5475df7"
ENDPOINT_SHA = "519cb0fd4e91ca827611c842f19911e5c08243d4d6694876d814aeb3dd4b988b"


def _rows(path, digest):
    with path.open("rb") as data:
        h = sha256()
        for chunk in iter(lambda: data.read(1024 * 1024), b""):
            h.update(chunk)
        if h.hexdigest() != digest:
            raise ValueError("expected frozen archive")
        data.seek(0)
        with gzip.GzipFile(fileobj=data, mode="rb") as stream:
            yield from map(json.loads, stream)


def _outcomes(block):
    single = block["double"]
    pairs = block["pair-d160"], block["reverse-d160"]
    if any(
        r["lower"] is None
        or not isinstance(r["center_covered"], bool)
        or not isinstance(r["separation_covered"], bool)
        for r in (single, *pairs)
    ):
        raise ValueError("diagnostic requires the complete observed panel")
    return {
        "split": single["lower"] > 0,
        "interval_failure": any(
            not (r["center_covered"] and r["separation_covered"])
            for r in (single, *pairs)
        ),
        "forward_two": pairs[0]["lower"] > 0,
        "reverse_two": pairs[1]["lower"] > 0,
    }


def _count(groups, arms, side, out):
    blocks = {
        a: {v["fixture"]: v for v in arm["rows"] if v["state"] == side}
        for a, arm in arms.items()
    }
    zeros = {}
    for a, block in blocks.items():
        z = block["zero"]
        if (
            not all(r["site_ok"] and r["external_ok"] for r in block.values())
            or z["status"] == "common_mode_unidentified"
        ):
            raise ValueError("unexpected missing gate or zero budget")
        zeros[a] = z["status"] == "zero_not_excluded"
    subsets = ["all"]
    if groups[side]["history"] == "at_risk":
        subsets.append("prior_" + groups[side]["group"])
    for target, other in (("fresh", "shared"), ("shared", "fresh")):
        obs = _outcomes(blocks[target])
        for subset in subsets:
            counter = out.setdefault(f"{side}/{target}/{subset}", {})
            for label, admitted in (("same", zeros[target]), ("cross", zeros[other])):
                if label not in counter:
                    counter[label] = Counter(dict.fromkeys(("base", "kept", *obs), 0))
                c = counter[label]
                c["base"] += 1
                if admitted:
                    c["kept"] += 1
                    c.update(obs)


def audit():
    prefix = _rows(BASE / "pilot" / "forecasts.jsonl.gz", PREFIX_SHA)
    endpoints = _rows(BASE / "evaluation" / "cohorts.jsonl.gz", ENDPOINT_SHA)
    out = {}
    for i, p, e in zip(range(24100, 28196), prefix, endpoints, strict=True):
        if p["cohort"] != i or e["cohort"] != i:
            raise ValueError("expected the original cohort pairing")
        for side in ("plus", "minus"):
            _count(p["groups"], e["arms"], side, out)
    return out


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
