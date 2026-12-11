"""Download the lecture's PDB entries and pin their checksums.

    python scripts/fetch_pdb.py            # download missing files, verify all
    python scripts/fetch_pdb.py --verify   # verify only, no network

Entries are listed in data/manifest.tsv. Files go to data/pdb/<ID>.pdb.
On first download the SHA-256 is written to data/pdb/SHA256SUMS; afterwards
every run checks against it. The instructor should run this once, inspect the
files, and commit data/pdb/ so that 40 participants do not all download from
RCSB at the start of the practical and all work on identical bytes.

Uses only the standard library.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifest.tsv"
PDB_DIR = ROOT / "data" / "pdb"
SUMS = PDB_DIR / "SHA256SUMS"
URL = "https://files.rcsb.org/download/{pdb_id}.pdb"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest() -> list[dict]:
    with MANIFEST.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh, delimiter="\t") if not r["pdb_id"].startswith("#")]
    return rows


def read_sums() -> dict[str, str]:
    if not SUMS.exists():
        return {}
    out = {}
    for line in SUMS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            out[name.strip()] = digest
    return out


def write_sums(sums: dict[str, str]) -> None:
    SUMS.write_text("".join(f"{d}  {n}\n" for n, d in sorted(sums.items())), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify", action="store_true", help="do not download; verify only")
    args = parser.parse_args()

    PDB_DIR.mkdir(parents=True, exist_ok=True)
    sums = read_sums()
    failures = 0
    for row in read_manifest():
        pdb_id = row["pdb_id"].upper()
        name = f"{pdb_id}.pdb"
        path = PDB_DIR / name
        if not path.exists():
            if args.verify:
                print(f"MISSING  {name}")
                failures += 1
                continue
            url = URL.format(pdb_id=pdb_id)
            print(f"download {url}")
            with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 (fixed https URL)
                path.write_bytes(resp.read())
        digest = sha256(path)
        if name not in sums:
            sums[name] = digest
            print(f"PINNED   {name} {digest}")
        elif sums[name] != digest:
            print(f"CHANGED  {name}: expected {sums[name]}, got {digest}")
            failures += 1
        else:
            print(f"OK       {name}")
    write_sums(sums)
    if failures:
        print(f"{failures} problem(s). Do not silently re-pin: find out why the file changed "
              "(RCSB re-mediates entries; see https://www.rcsb.org/versions/<ID>).",
              file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
