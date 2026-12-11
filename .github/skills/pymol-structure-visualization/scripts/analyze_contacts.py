#!/usr/bin/env python3
"""Inter-chain residue contact analysis — main entry point.

Computes inter-chain residue contacts from a PDB file, classifies them by chemistry, and writes CSV / JSON /
Mermaid network graphs / PyMOL visualisation scripts.

**No dependencies**: the core computation uses only the Python standard library — no PyMOL, no numpy,
no PLIP. PyMOL appears only as an optional dependency for rendering the scripts.

Usage::

    # Analyse contacts between two chains
    python analyze_contacts.py --input complex.pdb --chains A B --output out/

    # Analyse all chain pairs + generate a PyMOL script
    python analyze_contacts.py --input complex.pdb --output out/ --make-pymol

    # Contact type statistics only
    python analyze_contacts.py --input complex.pdb --chains A B --json out/contacts.json

Problems fixed when porting from the legacy ``pymol_show/`` repository
------------------------------------------
1. **The PyMOL GUI had to be launched** — every legacy script began with ``pymol.finish_launching(['pymol'])``
   and ended with ``cmd.zoom()``. This meant: no headless runs,
   no runs at all on machines without PyMOL, and no tests in CI. This skill fully separates the geometry
   from PyMOL rendering — the analysis is pure Python, and the PyMOL script is an **output**
   rather than a runtime dependency.
2. **Hard-coded personal paths** — legacy scripts hard-coded ``C:\\Users\\DELL\\Desktop\\1.pdb``.
   Everything now goes through command-line arguments.
3. **Contradictory classification tables** — ``donors``/``acceptors`` differed between scripts,
   and ASP/GLU were treated as donors in one place. Now unified in :mod:`contact_chemistry`.
4. **File names with spaces** — legacy script names such as ``interaction count.py`` and ``hbond count.py``
   needed quoting in the shell, and PyMOL's ``run`` command also handles paths with spaces
   poorly. All file names are now valid Python module names.
5. **PLIP result aggregation relied on fixed paths** — the legacy ``use plip find interact region.py``
   read ``C:\\Users\\DELL\\Desktop\\output\\*\\interaction_residues.txt``.
   Directory scanning is now supported, and PLIP report parsing is handled by the existing ``protein-interactions``
   skill (to avoid a duplicate implementation).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "protein-structure" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from typing import Optional  # noqa: E402

from bioagent_core import cli_parser, get_logger, run_cli  # noqa: E402
from bioagent_core.cli import SkillError  # noqa: E402
from contact_chemistry import (  # noqa: E402
    INTERACTION_TYPES,
    LIGAND_CONTACT,
    classify_pair_multi,
    describe_rules,
)
from contact_geometry import (  # noqa: E402
    DEFAULT_MAX_DISTANCE,
    AtomRef,
    ContactDetector,
    ResiduePair,
)

LOGGER = get_logger("bioagent.pymol-structure-visualization")

SKILL_NAME = "pymol-structure-visualization"


# ---------------------------------------------------------------- PDB reading


def _load_atoms(pdb_path: Path) -> tuple[list[AtomRef], dict]:
    """Read a PDB file and return the atom list and a structure summary.

    Uses the PDB parser bundled with the ``protein-structure`` skill first (no dependencies);
    falls back to this module's minimal parser if it is unavailable.
    """
    try:
        from pdb_parser import parse_pdb_file

        structure = parse_pdb_file(str(pdb_path))
        atoms: list[AtomRef] = []
        for atom in structure.atoms():
            atoms.append(AtomRef(
                serial=atom.serial,
                name=atom.name,
                res_name=atom.res_name,
                chain_id=atom.chain_id,
                res_seq=atom.res_seq,
                icode=atom.icode,
                x=atom.coord[0],
                y=atom.coord[1],
                z=atom.coord[2],
                element=atom.element,
                hetero=atom.hetatm,
            ))
        summary = structure.summary()
        summary["source"] = "protein-structure/pdb_parser"
        return atoms, summary

    except ImportError:
        LOGGER.debug("pdb_parser from protein-structure unavailable; using the built-in minimal parser")
        return _load_atoms_fallback(pdb_path)


def _load_atoms_fallback(pdb_path: Path) -> tuple[list[AtomRef], dict]:
    """Built-in minimal PDB parser (coordinates only, no full validation)."""
    atoms: list[AtomRef] = []
    chains: set[str] = set()
    residues: set[tuple[str, int, str]] = set()
    n_models = 0

    with pdb_path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            record = line[:6]
            if record == "MODEL ":
                n_models += 1
                continue
            if record == "ENDMDL":
                # Use only the first MODEL
                if n_models >= 1:
                    break
                continue
            if record not in ("ATOM  ", "HETATM"):
                continue

            try:
                serial = int(line[6:11].strip() or 0)
            except ValueError:
                serial = 0
            name = line[12:16].strip()
            res_name = line[17:20].strip()
            chain_id = line[21:22].strip() or "_"
            try:
                res_seq = int(line[22:26].strip() or 0)
            except ValueError:
                res_seq = 0
            icode = line[26:27].strip()
            try:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
            except ValueError:
                continue
            element = line[76:78].strip()

            chains.add(chain_id)
            residues.add((chain_id, res_seq, icode))
            atoms.append(AtomRef(
                serial=serial,
                name=name,
                res_name=res_name,
                chain_id=chain_id,
                res_seq=res_seq,
                icode=icode,
                x=x, y=y, z=z,
                element=element,
                hetero=(record == "HETATM"),
            ))

    summary = {
        "structure_id": pdb_path.stem,
        "n_models": max(n_models, 1),
        "n_chains": len(chains),
        "n_residues": len(residues),
        "n_atoms": len(atoms),
        "chain_ids": sorted(chains),
        "source": "builtin-fallback",
    }
    return atoms, summary


# ---------------------------------------------------------------- analysis


def _pair_record(
    pair: ResiduePair,
    include_histidine: bool,
    include_ambiguous_donors: bool,
) -> dict:
    """Turn a residue pair into a record dictionary (may contain several interaction types)."""
    types = classify_pair_multi(
        pair.res_name_a, pair.res_name_b, pair.min_distance,
        include_histidine=include_histidine,
        include_ambiguous_donors=include_ambiguous_donors,
    )
    return {
        "chain_a": pair.chain_a,
        "res_name_a": pair.res_name_a,
        "res_seq_a": pair.res_seq_a,
        "label_a": pair.label_a,
        "chain_b": pair.chain_b,
        "res_name_b": pair.res_name_b,
        "res_seq_b": pair.res_seq_b,
        "label_b": pair.label_b,
        "min_distance": round(pair.min_distance, 3),
        "n_atom_pairs": pair.n_atom_pairs,
        "interaction_types": types,
        "interaction_type": types[0] if types else "",
    }


def _res_sort(label: str) -> tuple:
    """Sort key for residue labels (chain + number)."""
    chain = label.split(":")[0]
    rest = label.split(":")[1] if ":" in label else label
    digits = "".join(ch for ch in rest if ch.isdigit())
    return (chain, int(digits or 0))


#: Display name and colours for the ligand contact type (handled separately, as it is not a residue-level chemistry type).
LIGAND_STYLE = {
    "name": LIGAND_CONTACT,
    "label": "Ligand contact",
    "color": "#7F7F7F",
    "pymol_color": "grey",
}


def _count_by_type(records: list[dict]) -> dict[str, int]:
    """Count contacts per interaction type.

    A residue pair can have several types (e.g. salt bridge + hydrogen bond); each is counted under its own type.
    Ligand contacts (``Ligand_contact``) have their own counter.
    """
    by_type: dict[str, int] = {rule.name: 0 for rule in INTERACTION_TYPES}
    by_type[LIGAND_CONTACT] = 0
    for record in records:
        for type_name in record["interaction_types"]:
            by_type[type_name] = by_type.get(type_name, 0) + 1
    return by_type


def _type_label(type_name: str) -> str:
    """Display name of a type."""
    for rule in INTERACTION_TYPES:
        if rule.name == type_name:
            return rule.label
    if type_name == LIGAND_CONTACT:
        return LIGAND_STYLE["label"]
    return type_name


def _analyze(
    atoms: list[AtomRef],
    chain_pairs: list[tuple[str, str]],
    max_distance: float,
    include_hetero: bool,
    ignore_hydrogen: bool,
    include_histidine: bool,
    include_ambiguous_donors: bool,
) -> dict:
    """Run the contact analysis and return the full result dictionary."""
    detector = ContactDetector(
        max_distance=max_distance,
        include_hetero=include_hetero,
        ignore_hydrogen=ignore_hydrogen,
    )
    detector.add_atoms(atoms)

    all_records: list[dict] = []
    per_pair: dict[str, int] = {}

    for chain_a, chain_b in chain_pairs:
        pairs = detector.detect(chain_a, chain_b)
        per_pair[f"{chain_a}-{chain_b}"] = len(pairs)
        for pair in pairs:
            record = _pair_record(pair, include_histidine, include_ambiguous_donors)
            record["chain_pair"] = f"{chain_a}-{chain_b}"
            all_records.append(record)

    # Count by type (a residue pair may have several types, each counted)
    by_type = _count_by_type(all_records)

    # Hotspot residues (taking part in the most interactions)
    hotspot_a: dict[str, int] = {}
    hotspot_b: dict[str, int] = {}
    for record in all_records:
        if not record["interaction_types"]:
            continue
        hotspot_a[record["label_a"]] = hotspot_a.get(record["label_a"], 0) + 1
        hotspot_b[record["label_b"]] = hotspot_b.get(record["label_b"], 0) + 1

    return {
        "contacts": all_records,
        "summary": {
            "n_contacts": len(all_records),
            "n_typed": sum(1 for r in all_records if r["interaction_types"]),
            "n_untyped": sum(1 for r in all_records if not r["interaction_types"]),
            "by_type": by_type,
            "per_chain_pair": per_pair,
            "hotspot_a": dict(sorted(hotspot_a.items(), key=lambda kv: (-kv[1], _res_sort(kv[0])))),
            "hotspot_b": dict(sorted(hotspot_b.items(), key=lambda kv: (-kv[1], _res_sort(kv[0])))),
        },
        "rules": describe_rules(),
    }


# ---------------------------------------------------------------- output


def _write_csv(records: list[dict], path: Path) -> Path:
    """Write the contact detail CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "Chain_Pair", "ChainA", "ResnA", "ResiA", "ChainB", "ResnB", "ResiB",
        "Min_Distance", "N_Atom_Pairs", "Interaction_Type", "All_Types",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for record in records:
            writer.writerow([
                record.get("chain_pair", ""),
                record["chain_a"], record["res_name_a"], record["res_seq_a"],
                record["chain_b"], record["res_name_b"], record["res_seq_b"],
                f"{record['min_distance']:.3f}",
                record["n_atom_pairs"],
                record["interaction_type"],
                "; ".join(record["interaction_types"]),
            ])
    return path


def _write_summary_csv(result: dict, path: Path) -> Path:
    """Write the per-type summary CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Interaction_Type", "Label", "Count"])
        for name, count in result["summary"]["by_type"].items():
            writer.writerow([name, _type_label(name), count])
    return path


#: Mermaid node colours (by primary type).
MERMAID_COLORS = {
    "Hydrogen_bond": "#4C78A8",
    "Salt_bridge": "#F58518",
    "Hydrophobic": "#54A24B",
    "Pi_Pi": "#B279A2",
    "Cation_Pi": "#E45756",
    LIGAND_CONTACT: "#7F7F7F",
}

#: PyMOL colours (by primary type).
PYMOL_COLORS = {
    "Hydrogen_bond": "marine",
    "Salt_bridge": "orange",
    "Hydrophobic": "forest",
    "Pi_Pi": "purple",
    "Cation_Pi": "red",
    LIGAND_CONTACT: "grey",
}


def _write_mermaid(result: dict, path: Path, max_nodes: int = 30) -> Path:
    """Build the Mermaid network graph."""
    path.parent.mkdir(parents=True, exist_ok=True)

    colors = MERMAID_COLORS

    contacts = [r for r in result["contacts"] if r["interaction_types"]]
    # Show multi-type and short-distance contacts first
    contacts.sort(key=lambda r: (-len(r["interaction_types"]), r["min_distance"]))
    contacts = contacts[:max_nodes]

    lines = ["graph LR"]
    lines.append("    %% Inter-chain residue contact network (generated by pymol-structure-visualization)")

    for record in contacts:
        label_a = record["label_a"].replace(":", "_")
        label_b = record["label_b"].replace(":", "_")
        primary = record["interaction_types"][0]
        color = colors.get(primary, "#999999")
        lines.append(
            f'    {label_a}["{record["label_a"]}"]'
            f' --> |"{record["min_distance"]:.1f}Å {primary}"|'
            f' {label_b}["{record["label_b"]}"]'
        )
        lines.append(f"    style {label_a} fill:{color},stroke:#333,color:#fff")
        lines.append(f"    style {label_b} fill:{color},stroke:#333,color:#fff")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _write_pymol(result: dict, path: Path) -> Path:
    """Build an interactive PyMOL visualisation script.

    This is an **output**, not a dependency — run it on a machine that has PyMOL.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    contacts = [r for r in result["contacts"] if r["interaction_types"]]
    by_type: dict[str, list[dict]] = {}
    for record in contacts:
        by_type.setdefault(record["interaction_types"][0], []).append(record)

    colors = PYMOL_COLORS

    lines = [
        "# Generated by pymol-structure-visualization — interactive PyMOL visualisation script",
        "#",
        "# How to run:",
        "#   pymol -r this_script.pml",
        "#   or in an open PyMOL session: run this_script.pml",
        "",
        "from pymol import cmd",
        "",
        "# Load the structure (change to your path as needed)",
        "# cmd.load('complex.pdb', 'complex')",
        "",
        "# Select and label contact residues",
        "cmd.set('dash_gap', 0.3)",
        "cmd.set('dash_radius', 0.15)",
        "cmd.set('label_size', 14)",
        "cmd.set('label_color', black)",
        "cmd.set('label_outline_color', white)",
        "",
    ]

    for type_name, records in by_type.items():
        color = colors.get(type_name, "grey")
        labels = [r["label_a"] for r in records] + [r["label_b"] for r in records]
        unique = sorted(set(labels))
        selection = " or ".join(unique)
        lines.append(f"# --- {type_name} ({len(records)} pairs) ---")
        lines.append(f"cmd.select('{type_name}_res', '({selection})')")
        lines.append(f"cmd.color('{color}', '{type_name}_res')")
        lines.append(f"cmd.show('sticks', '{type_name}_res')")
        lines.append(f"cmd.label('{type_name}_res', '\"%s%s\"')")
        lines.append("")

    lines.extend([
        "# Show all contact residues",
        "cmd.show('sticks', 'all and not polymer.hydrophobic')",
        "cmd.zoom('all')",
        "",
        "# Export an image (uncomment when needed)",
        "# cmd.png('contacts.png', width=1600, height=1200, dpi=300, ray=1)",
    ])

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _write_pymol_contacts(result: dict, path: Path) -> Path:
    """Build a ``distance``-based contact drawing script (reproduces the dashed style of the legacy repository)."""
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Inter-chain contact drawing script (pymol-structure-visualization)",
        "#",
        "# Draws dashed distance objects between atoms, coloured by type.",
        "",
        "from pymol import cmd",
        "",
        "cmd.set('dash_gap', 0.25)",
        "cmd.set('dash_radius', 0.12)",
        "",
    ]

    colors = PYMOL_COLORS

    for index, record in enumerate(result["contacts"]):
        if not record["interaction_types"]:
            continue
        primary = record["interaction_types"][0]
        color = colors.get(primary, "grey")
        name = f"contact_{index}"
        sel_a = f"chain {record['chain_a']} and resi {record['res_seq_a']}"
        sel_b = f"chain {record['chain_b']} and resi {record['res_seq_b']}"
        lines.append(f"cmd.distance('{name}', '{sel_a}', '{sel_b}', 6.0, mode=0)")
        lines.append(f"cmd.color('{color}', '{name}')")
        lines.append(f"cmd.set('dash_color', '{color}', '{name}')")

    lines.extend([
        "",
        "cmd.show('sticks', 'all and sidechain and not hydro')",
        "cmd.zoom('all')",
    ])

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- main entry point


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = cli_parser(
        prog=SKILL_NAME,
        description="Analyse inter-chain residue contacts from a PDB file and write CSV/JSON/Mermaid/PyMOL scripts",
        skill=SKILL_NAME,
    )
    parser.add_argument("--input", required=True, metavar="PDB", help="PDB structure file")
    parser.add_argument("--output", metavar="DIR", help="output directory (default: next to the input file)")
    parser.add_argument("--chains", nargs="+", metavar="ID", help="chain pair to analyse, e.g. A B (default: all chain pairs)")
    parser.add_argument("--max-distance", type=float, default=DEFAULT_MAX_DISTANCE,
                        help="maximum contact distance (Å, default 6.0)")
    parser.add_argument("--exclude-hetero", action="store_true",
                        help="ignore HETATM records (water, ions, ligands)")
    parser.add_argument("--include-hydrogen", action="store_true",
                        help="include hydrogen atoms (ignored by default)")
    parser.add_argument("--include-histidine", action="store_true",
                        help="treat HIS as positively charged (affects salt-bridge and cation-π counts)")
    parser.add_argument("--include-ambiguous-donors", action="store_true",
                        help="also treat ASP/GLU as weak hydrogen-bond donors")
    parser.add_argument("--min-distance", type=float, default=0.0,
                        help="only report contacts at least this far apart (Å)")
    parser.add_argument("--make-mermaid", action="store_true", help="generate the Mermaid network graph")
    parser.add_argument("--make-pymol", action="store_true", help="generate the PyMOL visualisation script")
    parser.add_argument("--make-pymol-contacts", action="store_true",
                        help="generate the distance-based contact drawing script")
    parser.add_argument("--json", metavar="PATH", help="write the full results as JSON")
    return parser


def main(args: argparse.Namespace) -> int:
    """Main entry point."""
    pdb_path = Path(args.input)
    if not pdb_path.exists():
        raise SkillError(f"input file does not exist: {pdb_path}")

    output_dir = Path(args.output) if args.output else pdb_path.parent / f"{pdb_path.stem}_contacts"
    output_dir.mkdir(parents=True, exist_ok=True)

    LOGGER.info("Reading structure: %s", pdb_path)
    atoms, summary = _load_atoms(pdb_path)
    LOGGER.info(
        "Structure summary: %d chain(s) / %d residue(s) / %d atom(s) (parser: %s)",
        summary.get("n_chains", 0), summary.get("n_residues", 0),
        summary.get("n_atoms", 0), summary.get("source", "?"),
    )

    available_chains = sorted({atom.chain_id for atom in atoms})
    if not available_chains:
        raise SkillError(f"no atoms found in file: {pdb_path}")

    # Decide which chain pairs to analyse
    if args.chains:
        if len(args.chains) != 2:
            raise SkillError("--chains needs exactly two chain identifiers (e.g. A B)")
        chain_a, chain_b = args.chains
        missing = [c for c in (chain_a, chain_b) if c not in available_chains]
        if missing:
            raise SkillError(f"chain {missing} not in structure (available: {available_chains})")
        chain_pairs = [(chain_a, chain_b)]
    else:
        chain_pairs = [
            (available_chains[i], available_chains[j])
            for i in range(len(available_chains))
            for j in range(i + 1, len(available_chains))
        ]

    LOGGER.info("Analysing chain pairs: %s", ", ".join(f"{a}-{b}" for a, b in chain_pairs))

    result = _analyze(
        atoms=atoms,
        chain_pairs=chain_pairs,
        max_distance=args.max_distance,
        include_hetero=not args.exclude_hetero,
        ignore_hydrogen=not args.include_hydrogen,
        include_histidine=args.include_histidine,
        include_ambiguous_donors=args.include_ambiguous_donors,
    )

    # Lower distance limit filter
    if args.min_distance > 0:
        result["contacts"] = [
            r for r in result["contacts"] if r["min_distance"] >= args.min_distance
        ]
        result["summary"]["by_type"] = _count_by_type(result["contacts"])
        result["summary"]["n_contacts"] = len(result["contacts"])
        result["summary"]["n_typed"] = sum(1 for r in result["contacts"] if r["interaction_types"])
        result["summary"]["n_untyped"] = sum(1 for r in result["contacts"] if not r["interaction_types"])

    summary_out = result["summary"]
    LOGGER.info(
        "%d contact pair(s) (%d classified, %d unclassified)",
        summary_out["n_contacts"], summary_out["n_typed"], summary_out["n_untyped"],
    )
    for type_name, count in summary_out["by_type"].items():
        LOGGER.info("  %-16s %d", type_name, count)

    # Write outputs
    written: list[str] = []

    if result["contacts"]:
        csv_path = _write_csv(result["contacts"], output_dir / "contacts.csv")
        written.append(str(csv_path))
        LOGGER.info("Contact details → %s", csv_path)

    summary_csv = _write_summary_csv(result, output_dir / "contact_summary.csv")
    written.append(str(summary_csv))

    if args.make_mermaid:
        path = _write_mermaid(result, output_dir / "contact_network.mmd")
        written.append(str(path))
        LOGGER.info("Mermaid network graph → %s", path)

    if args.make_pymol:
        path = _write_pymol(result, output_dir / "visualize_contacts.pml")
        written.append(str(path))
        LOGGER.info("PyMOL annotation script → %s", path)

    if args.make_pymol_contacts:
        path = _write_pymol_contacts(result, output_dir / "draw_contacts.pml")
        written.append(str(path))
        LOGGER.info("PyMOL contact drawing script → %s", path)

    json_path = Path(args.json) if args.json else output_dir / "contacts.json"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    written.append(str(json_path))
    LOGGER.info("Full results → %s", json_path)

    LOGGER.info("Wrote %d file(s) in total", len(written))
    return 0


if __name__ == "__main__":
    sys.exit(run_cli(main, parser=_build_parser(), skill=SKILL_NAME, version="1.0.0"))
