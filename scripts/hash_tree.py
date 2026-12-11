"""Compute or check SHA-256 hashes of the vendored skill directories.

The hash of a directory is the SHA-256 of the sorted list of
"<relative path>\\0<sha256 of file content with CRLF normalised to LF>\\n" lines.
CRLF normalisation keeps the hash identical on Windows and Linux checkouts.
__pycache__ directories and *.pyc files are ignored.

Usage:
    python scripts/hash_tree.py --check skills.lock.json
    python scripts/hash_tree.py --print .github/skills/protein-structure
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def hash_tree(directory: Path) -> str:
    lines = []
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        content = path.read_bytes().replace(b"\r\n", b"\n")
        rel = path.relative_to(directory).as_posix()
        lines.append(f"{rel}\0{hashlib.sha256(content).hexdigest()}\n")
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def check(lock_path: Path) -> int:
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    failures = 0
    for rel, expected in lock["vendored"].items():
        actual = hash_tree(REPO_ROOT / rel)
        status = "OK " if actual == expected else "MISMATCH"
        if actual != expected:
            failures += 1
        print(f"{status} {rel}")
    if failures:
        print(
            f"\n{failures} vendored director{'y' if failures == 1 else 'ies'} differ from "
            "skills.lock.json. Either restore them (bash scripts/vendor_skills.sh --update) "
            "or, if the change is deliberate, document it and update the lock.",
            file=sys.stderr,
        )
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", type=Path, help="lock file to verify against")
    group.add_argument("--print", type=Path, dest="print_dir", help="directory to hash")
    args = parser.parse_args()
    if args.print_dir:
        print(hash_tree(args.print_dir))
        return 0
    return check(args.check)


if __name__ == "__main__":
    sys.exit(main())
