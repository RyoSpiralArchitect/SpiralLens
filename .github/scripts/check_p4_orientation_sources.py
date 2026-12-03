"""Verify the published acquisition inputs against immutable Git blobs."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
ACQUISITION = "0f2dd33d50a6f14087fc457024c17b73ff54eb73"
INPUTS_SHA256 = "7e752ba51167105efbfe74bdb974f992124ad17d97ac392fa45dbb14dc967c22"


def main():
    payload = (ROOT / "docs/data/p4_orientation/inputs.json").read_bytes()
    if sha256(payload).hexdigest() != INPUTS_SHA256:
        raise ValueError("published orientation inputs changed")
    sources = json.loads(payload)["sources"]
    for path, expected in sources.items():
        content = subprocess.check_output(
            ["git", "cat-file", "blob", f"{ACQUISITION}:{path}"], cwd=ROOT
        )
        if sha256(content).hexdigest() != expected:
            raise ValueError(f"source digest mismatch at {ACQUISITION}:{path}")
    print(f"{len(sources)} source digests match acquisition commit {ACQUISITION}")


if __name__ == "__main__":
    main()
