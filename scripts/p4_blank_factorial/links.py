"""Check pairing and selection against measured values before any outcome tally."""

from math import isclose, isfinite
import re

from p4_blind_forecast import analysis as blind
from p4_noise_renewal import panel as history
from p4_transfer_frontier import analysis as reader

from . import acquire as a
from .policy import ARMS, SIDES, decide


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _sha(s):
    require(isinstance(s, str) and re.fullmatch("[0-9a-f]{64}", s), "invalid digest")
    return s


def _validate_history(p):
    for cell in p["history"]:
        _sha(cell["rows_sha256"])
        require(set(cell["states"]) == set(a.STATES), "missing history sign")
        for rec in cell["states"].values():
            history._controls(rec)
            a.old.blank(rec["zero"])
            require(
                isinstance(rec["reason"], str) and rec["reason"], "unknown blank reason"
            )
            for f, misses in rec["misses"].items():
                require(
                    f in a.old.FIXTURES
                    and misses
                    and misses == [k for k in a.ROLES if k in misses],
                    "invalid role failure",
                )
            bad = rec["exceptions"]
            require(set(bad) <= set(a.TARGETS), "unknown fixture")
            require(
                (rec["single"] == reader.ONE or "double" in bad)
                and (
                    "double" not in bad
                    or (bad["double"]["status"], bad["double"]["lower"])
                    == (rec["single"], rec["lower"])
                ),
                "lost single exception",
            )
            for f, item in bad.items():
                lo, hi = item["lower"], item["upper"]
                center, sep = item["center_covered"], item["separation_covered"]
                status = item["status"]
                if status in (reader.ONE, reader.TWO):
                    truth = 0 if f == "double" else 0.16
                    require(
                        all(type(v) in (float, int) and isfinite(v) for v in (lo, hi))
                        and 0 <= lo <= hi
                        and (lo > 0) == (status == reader.TWO)
                        and type(center) is bool
                        and sep is (lo <= truth <= hi)
                        and not (center and sep),
                        "bad interval exception",
                    )
                else:
                    require(
                        status
                        in reader.OUTCOMES | {reader.EXTERNAL_VETO, reader.SITE_VETO}
                        and lo is hi is center is sep is None,
                        "bad missing exception",
                    )


def _row(p, row, fixture, state):
    c = p["cohort"]
    require(
        type(row["cohort"]) is int
        and row["cohort"] == c
        and row["fixture"] == fixture
        and row["state"] == state
        and row["token"] == a.raw.token(c, fixture)
        and p["theta"] == row["theta"]
        and isclose(
            abs(complex(row["bx"], row["by"]) - a.raw.command(state)),
            0.0,
            abs_tol=1e-18,
        ),
        "unpaired fixture, command or geometry",
    )
    require(len(row["background_hashes"]) == 3, "invalid background channels")
    for v in (*row["background_hashes"], row["on_hash"], row["off_hash"]):
        _sha(v)
    obs = reader._observe(row)
    if fixture == "zero":
        blind._zero_details(row)
        _sha(row["full_sha256"])
    else:
        require(row["zero_diagnostic"] is None, "target contains blank")
        if obs.separation is not None:
            truth = 0 if fixture == "double" else 0.16
            require(
                obs.separation == (row["lower"] <= truth <= row["upper"]),
                "incorrect spacing score",
            )
    return obs


def background(r):
    return (
        tuple(r["background_hashes"]),
        r["off_hash"],
        r["external_ok"],
        r["site_ok"],
        r["external_seal"],
        r["site_seal"],
        r["budget_seal"],
    )


def validate_pilot(c, p, seen):
    require(
        type(p["cohort"]) is int and p["cohort"] == c and isfinite(p["theta"]),
        "misbound pilot ID",
    )
    unit = complex(*p["offset"]) / 48e-6
    require(isclose(abs(unit), 1, rel_tol=0, abs_tol=1e-14), "wrong direction")
    history._offset(p, unit, 48)
    for r, cell in zip(a.old.RADII, p["history"], strict=True):
        history._offset(cell, unit, r)
    _validate_history(p)
    groups = {s: a.old.membership(p["history"], s) for s in SIDES}
    require(p["groups"] == groups, "altered history or grouping")
    prior = {s: groups[s]["group"] for s in SIDES}
    arms = p["blanks"]
    require(set(arms) == set(ARMS), "incomplete blank matrix")
    streams = {key: arms[key + key]["noise"] for key in ("S", "I")}
    history._check_noise(p["noise"], *streams.values())
    hashes = {_sha(h) for v in (p["noise"], *streams.values()) for h in v.values()}
    require(not seen.intersection(hashes), "noise reused across IDs")
    seen.update(hashes)
    ons, bgs = {}, {}
    for arm, entry in arms.items():
        require(entry["noise"] == a.cross(arm, streams), "misbound blank noise")
        for state, row in zip(a.STATES, entry["rows"], strict=True):
            _row(p, row, "zero", state)
            bg = background(row)
            require(
                ons.setdefault(arm[0], row["on_hash"]) == row["on_hash"]
                and bgs.setdefault((arm[1], state), bg) == bg,
                "changed blank channels",
            )
        require(
            entry["decision"] == decide(prior, a.signed(entry["rows"])),
            "blank-only choice changed",
        )
    require(
        len(set(ons.values())) == 2
        and len({h for bg in bgs.values() for h in (*bg[0], bg[1])}) == 24,
        "replacement channels not distinct",
    )


def validate_target(p, e):
    require(
        type(e["cohort"]) is int
        and p["cohort"] == e["cohort"]
        and e["offset"] == p["offset"]
        and e["micro"] == 48
        and e["noise"] == p["blanks"]["SS"]["noise"],
        "misbound target stream",
    )
    ons = {}
    coords = ((s, f) for s in a.STATES for f in a.TARGETS)
    bg = {r["state"]: background(r) for r in p["blanks"]["SS"]["rows"]}
    for (state, fixture), row in zip(coords, e["rows"], strict=True):
        _row(p, row, fixture, state)
        require(
            background(row) == bg[state]
            and ons.setdefault(fixture, row["on_hash"]) == row["on_hash"],
            "changed target channel or transfer",
        )
    require(
        len(set(ons.values()) | {v["rows"][0]["on_hash"] for v in p["blanks"].values()})
        == 5,
        "subject channels reused across fixtures",
    )
