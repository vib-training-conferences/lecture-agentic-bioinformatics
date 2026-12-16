"""Post-processing of the skill outputs for the lecture.

The vendored skills write their own CSV/JSON files. This module turns those
files into the two things the exercises ask for:

1. ``residue_hotspots``: a per-residue table of inter-chain contacts
   (from ``contacts.csv`` written by ``pymol-structure-visualization``),
   ranked by number of contacts and of typed contacts.
2. ``crosscheck_with_biopython``: an independent count of chains, residues and
   atoms with Biopython, compared with ``structure_analysis.json`` written by
   ``protein-structure``. Two parsers agreeing is a cheap sanity check on
   agent-run analyses.

Everything here is deterministic: no random numbers, stable sort keys, and
figure files written without timestamps.

Command line:

    python -m src.interface_report hotspots results/contacts/contacts.csv \
        --top 10 --out results/hotspots.csv --figure results/hotspots.png

    python -m src.interface_report crosscheck data/pdb/1BRS.pdb \
        results/structure/structure_analysis.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

CONTACT_COLUMNS = [
    "Chain_Pair", "ChainA", "ResnA", "ResiA", "ChainB", "ResnB", "ResiB",
    "Min_Distance", "N_Atom_Pairs", "Interaction_Type", "All_Types",
]


def load_contacts(path: str | Path) -> pd.DataFrame:
    """Read ``contacts.csv`` (UTF-8 with BOM) and check its columns."""
    df = pd.read_csv(path, encoding="utf-8-sig", dtype={"ResiA": str, "ResiB": str})
    missing = [c for c in CONTACT_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path}: missing columns {missing}; is this a contacts.csv?")
    df["Interaction_Type"] = df["Interaction_Type"].fillna("")
    df["All_Types"] = df["All_Types"].fillna("")
    return df


def residue_hotspots(contacts: pd.DataFrame, top: int | None = None) -> pd.DataFrame:
    """Rank interface residues on both sides by their number of contacts.

    Returns one row per residue with columns
    ``residue`` (e.g. ``A:LYS27``), ``chain``, ``resname``, ``resi``,
    ``n_contacts``, ``n_typed`` and ``types`` (sorted, semicolon-separated).
    Ties are broken by residue label so that the order is reproducible.
    """
    sides = []
    for side in ("A", "B"):
        part = contacts[[f"Chain{side}", f"Resn{side}", f"Resi{side}", "All_Types"]].copy()
        part.columns = ["chain", "resname", "resi", "types"]
        sides.append(part)
    long = pd.concat(sides, ignore_index=True)
    long["residue"] = long["chain"] + ":" + long["resname"] + long["resi"].astype(str)
    long["typed"] = long["types"] != ""

    def join_types(values: pd.Series) -> str:
        # All_Types is written as "Hydrogen_bond; Salt_bridge" (semicolon + space)
        found = {t.strip() for v in values for t in v.split(";") if t.strip()}
        return ";".join(sorted(found))

    table = (
        long.groupby(["residue", "chain", "resname", "resi"], as_index=False)
        .agg(n_contacts=("typed", "size"), n_typed=("typed", "sum"), types=("types", join_types))
        .sort_values(["n_contacts", "n_typed", "residue"], ascending=[False, False, True],
                     kind="mergesort")
        .reset_index(drop=True)
    )
    table["n_typed"] = table["n_typed"].astype(int)
    return table.head(top) if top else table


def plot_hotspots(table: pd.DataFrame, path: str | Path, title: str = "") -> None:
    """Horizontal bar chart of contacts per residue (typed vs untyped)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = table.iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 0.35 * len(data) + 1.2))
    ax.barh(data["residue"], data["n_typed"], label="typed contact", color="#2b6cb0")
    ax.barh(data["residue"], data["n_contacts"] - data["n_typed"], left=data["n_typed"],
            label="untyped (distance only)", color="#a0aec0")
    ax.set_xlabel("inter-chain residue contacts")
    ax.set_title(title)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    # metadata=None-like settings keep the PNG byte-stable across runs
    fig.savefig(path, dpi=150, metadata={"Software": None})
    plt.close(fig)


def crosscheck_with_biopython(pdb_path: str | Path, structure_json: str | Path,
                              model_index: int = 0) -> pd.DataFrame:
    """Compare per-chain residue and atom counts: Biopython vs the skill.

    The skill counts every residue record in a chain, including HETATM groups
    and waters, so the comparison (``match``) uses all residues. The number of
    standard amino-acid residues is reported separately (``bio_standard``).
    Differences are reported, not hidden.
    """
    from Bio.PDB import PDBParser

    structure = PDBParser(QUIET=True).get_structure("x", str(pdb_path))
    model = list(structure)[model_index]
    bio_rows = {}
    for chain in model:
        residues = list(chain)
        bio_rows[chain.id] = {
            "bio_residues": len(residues),
            "bio_standard": sum(1 for r in residues if r.id[0] == " "),
            "bio_atoms": sum(len(r) for r in residues),
        }

    report = json.loads(Path(structure_json).read_text(encoding="utf-8"))
    skill_chains = {c["chain_id"]: c for c in report["structures"][0]["chains"]}

    rows = []
    for chain_id in sorted(set(bio_rows) | set(skill_chains)):
        b = bio_rows.get(chain_id, {})
        s = skill_chains.get(chain_id, {})
        rows.append({
            "chain": chain_id,
            "bio_residues": b.get("bio_residues"),
            "skill_residues": s.get("n_residues"),
            "bio_standard": b.get("bio_standard"),
            "bio_atoms": b.get("bio_atoms"),
            "skill_atoms": s.get("n_atoms"),
        })
    table = pd.DataFrame(rows)
    table["match"] = (table["bio_residues"] == table["skill_residues"]) & (
        table["bio_atoms"] == table["skill_atoms"])
    return table


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    h = sub.add_parser("hotspots", help="rank interface residues from contacts.csv")
    h.add_argument("contacts_csv")
    h.add_argument("--top", type=int, default=10)
    h.add_argument("--out", help="write the table as CSV")
    h.add_argument("--figure", help="write a PNG bar chart")
    h.add_argument("--title", default="")

    c = sub.add_parser("crosscheck", help="compare residue/atom counts with Biopython")
    c.add_argument("pdb")
    c.add_argument("structure_json")

    args = parser.parse_args(argv)
    pd.set_option("display.width", 120)

    if args.command == "hotspots":
        table = residue_hotspots(load_contacts(args.contacts_csv), top=args.top)
        print(table.to_string(index=False))
        if args.out:
            table.to_csv(args.out, index=False)
        if args.figure:
            plot_hotspots(table, args.figure, title=args.title)
        return 0

    table = crosscheck_with_biopython(args.pdb, args.structure_json)
    print(table.to_string(index=False))
    return 0 if bool(table["match"].all()) else 1


if __name__ == "__main__":
    sys.exit(_main())
