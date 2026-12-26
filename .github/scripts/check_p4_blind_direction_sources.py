"""Audit published blind-run custody from Git objects; no simulation or third-party packages."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
BASE = "docs/data/p4_blind_direction"
PLAN = "docs/P4_BLIND_DIRECTION_PLAN.md"
PILOT = f"{BASE}/pilot"
EVAL = f"{BASE}/evaluation"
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


def main():
    h = json.loads((ROOT / BASE / "history.json").read_bytes())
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
        (reg, (PILOT, EVAL)),
        (source, (PILOT, EVAL)),
        (pilot, (EVAL,)),
    ):
        require(
            not git("ls-tree", "-z", rev, "--", *forbidden),
            f"premature artifacts at {rev}",
        )

    pp = published_files(PILOT, PILOT_FILES)
    require(
        set(
            git("ls-tree", "-rz", "--name-only", pilot, "--", PILOT)
            .decode()
            .split("\0")[:-1]
        )
        == {f"{PILOT}/{name}" for name in PILOT_FILES},
        "unexpected original pilot tree",
    )
    for name, data in pp.items():
        require(blob(pilot, f"{PILOT}/{name}") == data, f"sealed pilot changed: {name}")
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
    require(digest(blob(reg, PLAN)) == sources[PLAN], "plan differs from registration")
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

    ep = published_files(EVAL, EVAL_FILES)
    manifest = json.loads(ep["manifest.json"])
    require(
        digest(ep["manifest.json"]) == h["evaluation_manifest_sha256"],
        "wrong evaluation manifest",
    )
    require(
        (
            manifest["pilot_seal_sha256"],
            manifest["cohorts_sha256"],
            manifest["summary_sha256"],
        )
        == (
            h["pilot_seal_sha256"],
            digest(ep["cohorts.jsonl.gz"]),
            digest(ep["summary.json"]),
        ),
        "evaluation not tied to the original pilot seal and evidence",
    )
    print(
        f"Verified registration → {len(sources)} frozen sources → sealed pilots → evaluation."
    )


if __name__ == "__main__":
    main()
