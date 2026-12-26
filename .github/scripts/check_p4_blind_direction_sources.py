"""Audit published blind-run custody from Git objects; no simulation or third-party packages."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
BASE = "docs/data/p4_blind_direction"
PLAN = "docs/P4_BLIND_DIRECTION_PLAN.md"
PILOT_FILES = ("inputs.json", "forecasts.jsonl.gz", "seal.json")
EVAL_FILES = ("manifest.json", "cohorts.jsonl.gz", "summary.json")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def blob(rev, path):
    return git("cat-file", "blob", f"{rev}:{path}")


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def require_hex(value, length):
    require(
        type(value) is str and re.fullmatch(rf"[a-f0-9]{{{length}}}", value),
        f"expected a full lowercase hexadecimal identifier of length {length}",
    )


def published_files(folder, names):
    here = ROOT / folder
    require(
        {p.name for p in here.iterdir()} == set(names),
        f"unexpected artifact inventory at {folder}",
    )
    return {name: (here / name).read_bytes() for name in names}


def main(
    *,
    projection=False,
    constant_repeat=False,
    zero_survival=False,
    zero_persistence=False,
    noise_renewal=False,
    blank_factorial=False,
):
    if blank_factorial:
        base, plan = "docs/data/p4_blank_factorial", "docs/P4_BLANK_FACTORIAL_PLAN.md"
    elif noise_renewal:
        base, plan = "docs/data/p4_noise_renewal", "docs/P4_NOISE_RENEWAL_PLAN.md"
    elif zero_persistence:
        base, plan = "docs/data/p4_zero_persistence", "docs/P4_ZERO_PERSISTENCE_PLAN.md"
    elif zero_survival:
        base, plan = "docs/data/p4_zero_survival", "docs/P4_ZERO_SURVIVAL_PLAN.md"
    elif constant_repeat:
        base, plan = "docs/data/p4_constant_repeat", "docs/P4_CONSTANT_REPEAT_PLAN.md"
    elif projection:
        base, plan = (
            "docs/data/p4_direction_projection",
            "docs/P4_DIRECTION_PROJECTION_PLAN.md",
        )
    else:
        base, plan = BASE, PLAN
    pilot_path, eval_path = f"{base}/pilot", f"{base}/evaluation"
    h = json.loads((ROOT / base / "history.json").read_bytes())
    commit_keys = ("registration_commit", "source_commit", "pilot_commit")
    receipt_keys = ("pilot_seal_sha256", "evaluation_manifest_sha256")
    require(set(h) == set(commit_keys + receipt_keys), "unexpected history schema")
    for key in commit_keys:
        require_hex(h[key], 40)
        require(git("cat-file", "-t", h[key]) == b"commit\n", f"not a commit: {key}")
    for key in receipt_keys:
        require_hex(h[key], 64)
    reg, source, pilot = (h[k] for k in commit_keys)
    head = git("rev-parse", "HEAD").decode().strip()
    for earlier, later in ((reg, source), (source, pilot), (pilot, head)):
        require(earlier != later, f"duplicate chronology step: {earlier}")
        git("merge-base", "--is-ancestor", earlier, later)

    # A normal ls-tree exit with zero bytes verifies absence without treating
    # errors (missing objects or a shallow history) as proof of absence.
    for rev, forbidden in (
        (reg, (pilot_path, eval_path)),
        (source, (pilot_path, eval_path)),
        (pilot, (eval_path,)),
    ):
        require(
            not git("ls-tree", "-z", rev, "--", *forbidden),
            f"premature artifacts at {rev}",
        )

    pp = published_files(pilot_path, PILOT_FILES)
    require(
        set(
            git("ls-tree", "-rz", "--name-only", pilot, "--", pilot_path)
            .decode()
            .split("\0")[:-1]
        )
        == {f"{pilot_path}/{name}" for name in PILOT_FILES},
        "unexpected original pilot tree",
    )
    for name, data in pp.items():
        require(
            blob(pilot, f"{pilot_path}/{name}") == data, f"sealed pilot changed: {name}"
        )
    seal = json.loads(pp["seal.json"])
    require(digest(pp["seal.json"]) == h["pilot_seal_sha256"], "wrong pilot seal")
    require(
        (seal["inputs_sha256"], seal["forecasts_sha256"])
        == (digest(pp["inputs.json"]), digest(pp["forecasts.jsonl.gz"])),
        "pilot seal does not address inputs and forecasts",
    )
    sources = json.loads(pp["inputs.json"])["sources"]
    require(
        {
            PLAN,
            *(
                f"scripts/p4_blind_forecast/{n}.py"
                for n in ("acquire", "predict", "analysis", "panel")
            ),
        }
        <= sources.keys(),
        "missing blind plan or source",
    )
    if (
        projection
        or constant_repeat
        or zero_survival
        or zero_persistence
        or noise_renewal
        or blank_factorial
    ):
        require(
            {
                "docs/P4_DIRECTION_PROJECTION_PLAN.md",
                *(
                    f"scripts/p4_direction_projection/{n}.py"
                    for n in ("bound", "analysis", "panel")
                ),
            }
            <= sources.keys(),
            "missing projection plan or source",
        )
    if (
        constant_repeat
        or zero_survival
        or zero_persistence
        or noise_renewal
        or blank_factorial
    ):
        require(
            {
                "docs/P4_CONSTANT_REPEAT_PLAN.md",
                *(
                    f"scripts/p4_constant_repeat/{n}.py"
                    for n in ("acquire", "analysis", "panel")
                ),
            }
            <= sources.keys(),
            "missing constant-repeat plan or source",
        )
    if zero_survival or zero_persistence or noise_renewal or blank_factorial:
        require(
            {
                "docs/P4_ZERO_SURVIVAL_PLAN.md",
                *(
                    f"scripts/p4_zero_survival/{n}.py"
                    for n in ("forecast", "analysis", "panel")
                ),
            }
            <= sources.keys(),
            "missing independent zero pilot plan or source",
        )
    if zero_persistence or noise_renewal or blank_factorial:
        require(
            {
                "docs/P4_ZERO_PERSISTENCE_PLAN.md",
                *(
                    f"scripts/p4_zero_persistence/{n}.py"
                    for n in ("acquire", "analysis", "panel")
                ),
            }
            <= sources.keys(),
            "missing zero crossover plan or source",
        )
    if noise_renewal or blank_factorial:
        require(
            {
                "docs/P4_NOISE_RENEWAL_PLAN.md",
                *(
                    f"scripts/p4_noise_renewal/{n}.py"
                    for n in ("acquire", "analysis", "panel", "reliability")
                ),
            }
            <= sources.keys(),
            "missing renewal plan or source",
        )
    if blank_factorial:
        require(
            {
                plan,
                *(
                    f"scripts/p4_blank_factorial/{n}.py"
                    for n in ("acquire", "analysis", "links", "panel", "policy")
                ),
            }
            <= sources.keys(),
            "missing factorial plan or source",
        )
    require(digest(blob(reg, plan)) == sources[plan], "plan differs from registration")
    for path, expected in sources.items():
        p = PurePosixPath(path)
        require(
            not p.is_absolute() and ".." not in p.parts and str(p) == path,
            "invalid Git path",
        )
        require_hex(expected, 64)
        require(
            digest(blob(source, path)) == expected, f"source digest mismatch: {path}"
        )
    require(
        not git(
            "diff",
            "--no-ext-diff",
            "--name-only",
            "-z",
            source,
            pilot,
            "--",
            *sources.keys(),
        ),
        "frozen sources changed before the pilot commit",
    )

    shards = ("first.jsonl.gz", "last.jsonl.gz")
    names = (
        (*shards, "summary.json", "manifest.json") if zero_persistence else EVAL_FILES
    )
    ep = published_files(eval_path, names)
    manifest = json.loads(ep["manifest.json"])
    require(
        digest(ep["manifest.json"]) == h["evaluation_manifest_sha256"],
        "wrong evaluation manifest",
    )
    data_match = (
        manifest["shards_sha256"] == {name: digest(ep[name]) for name in shards}
        if zero_persistence
        else manifest["cohorts_sha256"] == digest(ep["cohorts.jsonl.gz"])
    )
    require(
        data_match
        and manifest["pilot_seal_sha256"] == h["pilot_seal_sha256"]
        and manifest["summary_sha256"] == digest(ep["summary.json"]),
        "evaluation not tied to the original pilot seal and evidence",
    )
    print(
        f"Verified registration → {len(sources)} frozen sources → sealed pilots → evaluation."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--projection",
        action="store_true",
        help="audit the paired direction-projection campaign",
    )
    mode.add_argument(
        "--constant-repeat",
        action="store_true",
        help="audit the four-arm constant calibration",
    )
    mode.add_argument(
        "--zero-survival", action="store_true", help="audit the independent zero screen"
    )
    mode.add_argument(
        "--zero-persistence",
        action="store_true",
        help="audit the matched and redrawn crossover",
    )
    mode.add_argument(
        "--noise-renewal",
        action="store_true",
        help="audit the sealed prefix and both 48 continuations",
    )
    mode.add_argument(
        "--blank-factorial",
        action="store_true",
        help="audit sealed blank decisions and common targets",
    )
    main(**vars(parser.parse_args()))
