"""Post-outcome only: where are signed blank passes gained or lost in 5° slices?

No simulation and no optimisation. Cohort × sign counts overlap across
couplings. This diagnostic requires the complete archived study.
"""

from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from math import acos, degrees, hypot
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2] / "docs/data/p4_blank_factorial"
PILOT = "cfc40cab2cfcbc5ded6fd2776c1484645e9944cd33778c722f22ea0fb5ecc659"
TARGETS = "46160204e1d69b298a9b1d91b3a1b90b2eb45dfd99166b69fb92351c67d49467"
ARMS = ("SS", "IS", "SI", "II")
SIDES = ("plus", "minus")
FIELDS = (
    "arm",
    "side",
    "from_deg",
    "to_deg",
    "all",
    "at_risk",
    "prior",
    "kept",
    "gained_vs_SS",
    "lost_vs_SS",
    "split",
    "split_both_signs_eligible",
    "split_unique",
    "split_with_role_miss",
    "interval_failure",
    "pair_miss",
    "kept_with_role_miss",
    "forward",
    "reverse",
)


def records(path, expected):
    with path.open("rb") as f:
        h = sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
        if h.hexdigest() != expected:
            raise ValueError("unexpected archive")
        f.seek(0)
        with gzip.GzipFile(fileobj=f) as rows:
            yield from map(json.loads, rows)


def recount():
    table = {
        (k, s, b): Counter() for k in ARMS for s in SIDES for b in range(0, 180, 5)
    }
    left = records(ROOT / "pilot/forecasts.jsonl.gz", PILOT)
    right = records(ROOT / "evaluation/cohorts.jsonl.gz", TARGETS)
    for c, p, e in zip(range(30100, 38292), left, right, strict=True):
        if p["cohort"] != c or e["cohort"] != c:
            raise ValueError("expected paired archive")
        x, y = p["offset"]
        for s in SIDES:
            t = [r for r in e["rows"] if r["state"] == s]
            if [r["fixture"] for r in t] != [
                "double",
                "pair-d160",
                "reverse-d160",
            ] or any(
                r["lower"] is None or not r["external_ok"] or not r["site_ok"]
                for r in t
            ):
                raise ValueError("incomplete targets")
            bx, by = t[0]["bx"], t[0]["by"]
            angle = degrees(
                acos(max(-1, min(1, (x * bx + y * by) / (hypot(x, y) * hypot(bx, by)))))
            )
            b = min(175, int(angle // 5) * 5)
            risk = p["groups"][s]["history"] == "at_risk"
            prior = risk and p["groups"][s]["group"] == "retained"
            baseline = p["blanks"]["SS"]["decision"]["fixed"][s] == "retained"
            for k in ARMS:
                d = p["blanks"][k]["decision"]
                z = next(r for r in p["blanks"][k]["rows"] if r["state"] == s)
                if d["fixed"][s] == "unavailable":
                    raise ValueError("incomplete blank")
                eligible = d["fixed"][s] == "retained"
                out = table[k, s, b]
                out.update(
                    {
                        "all": 1,
                        "at_risk": risk,
                        "prior": prior,
                        "gained_vs_SS": risk and eligible and not baseline,
                        "lost_vs_SS": risk and baseline and not eligible,
                    }
                )
                if not (risk and eligible):
                    continue
                split = t[0]["lower"] > 0
                miss = not all(all(r["roles_covered"].values()) for r in [*t, z])
                fails = [
                    not (r["center_covered"] and r["separation_covered"]) for r in t
                ]
                out.update(
                    {
                        "kept": 1,
                        "split": split,
                        "interval_failure": any(fails),
                        "pair_miss": any(fails[1:]),
                        "kept_with_role_miss": miss,
                        "split_with_role_miss": split and miss,
                        "split_both_signs_eligible": split and d["choice"] == "both",
                        "split_unique": split and d["choice"] == s,
                        "forward": t[1]["lower"] > 0,
                        "reverse": t[2]["lower"] > 0,
                    }
                )
    for (arm, s, b), t in table.items():
        yield dict(
            arm=arm, side=s, from_deg=b, to_deg=b + 5, **{k: t[k] for k in FIELDS[4:]}
        )


if __name__ == "__main__":
    report = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    report.writeheader()
    report.writerows(recount())
