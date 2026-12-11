"""Derive a synthetic protein-"ligand" file for offline PLIP practice.

Takes data/synthetic/two_chain_complex.pdb (hand-built idealised geometry from
the upstream quickstart) and re-labels every chain-B ATOM record as a HETATM
residue named LIG. The coordinates are unchanged. The result is NOT a real
protein-ligand complex; it exists only so that PLIP and the protein-interactions
skill can be exercised without network access.

Deterministic: same input bytes -> same output bytes.

    python scripts/make_synthetic_ligand.py
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "synthetic" / "two_chain_complex.pdb"
DST = ROOT / "data" / "synthetic" / "synthetic_ligand_complex.pdb"


def main() -> None:
    out = ["REMARK 900 SYNTHETIC: derived from two_chain_complex.pdb by",
           "REMARK 900 scripts/make_synthetic_ligand.py; chain B relabelled as HETATM LIG.",
           "REMARK 900 NOT experimental coordinates."]
    for line in SRC.read_text(encoding="utf-8").splitlines():
        if line.startswith("ATOM") and len(line) > 21 and line[21] == "B":
            line = "HETATM" + line[6:17] + "LIG" + line[20:]
        out.append(line)
    DST.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {DST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
