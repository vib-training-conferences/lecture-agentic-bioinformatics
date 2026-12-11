#!/usr/bin/env python3
"""Interaction network graphs (Mermaid) and PyMOL annotation scripts.

- :func:`build_mermaid` — build a residue interaction network as a Mermaid flowchart;
- :func:`build_pymol_script` — build an annotation script that can be ``run`` directly in PyMOL,
  showing interacting residues as sticks and interactions as labelled dashed lines;
- :func:`residue_statistics` — residue-level statistics (how many interactions each residue takes part in).

Usage:
    from interaction_network import build_mermaid, build_pymol_script
    md = build_mermaid(interactions)
    pml = build_pymol_script(interactions, structure="model.pdb")
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bioagent_core import get_logger  # noqa: E402
from plip_parser import parse_plip_xml  # noqa: E402

logger = get_logger("bioagent.protein-interactions")

__all__ = [
    "build_mermaid",
    "build_pymol_script",
    "residue_statistics",
    "INTERACTION_COLORS",
    "INTERACTION_STYLES",
]

# Mermaid edge colours
INTERACTION_COLORS = {
    "salt_bridges": "#E74C3C",
    "hydrophobic_interactions": "#F39C12",
    "hydrogen_bonds": "#3498DB",
    "pi_cation_interactions": "#9B59B6",
    "pi_stacks": "#E91E63",
    "water_bridges": "#00BCD4",
    "halogen_bonds": "#FFC107",
    "metal_complexes": "#27AE60",
}

# PyMOL line styles
INTERACTION_STYLES = {
    "hydrogen_bonds": ("blue", 2.5, 0.7),
    "salt_bridges": ("yellow", 2.5, 0.8),
    "hydrophobic_interactions": ("grey", 2.0, 0.6),
    "pi_stacks": ("magenta", 2.5, 0.7),
    "pi_cation_interactions": ("violet", 2.5, 0.7),
    "water_bridges": ("cyan", 2.0, 0.5),
    "halogen_bonds": ("orange", 2.0, 0.6),
    "metal_complexes": ("green", 2.5, 0.8),
}

_SAFE = re.compile(r"[^0-9A-Za-z_]")


def _residue_key(record_part: dict) -> str:
    """Build a stable key of the form ``CHAIN:RESNAME+NUM`` from residue information.

    Ligand residues (no chain identifier) use ``LIG`` as chain identifier, so they group together in the network.
    """
    chain = record_part.get("reschain") or record_part.get("chain") or ""
    resname = record_part.get("restype") or record_part.get("resname") or "UNK"
    resnr = record_part.get("resnr") or "?"
    if not chain:
        chain = "LIG"
    return f"{chain}:{resname}+{resnr}"


def _display(key: str) -> str:
    """Turn a residue key into a human-readable label (``TYR102``)."""
    body = key.split(":", 1)[-1]
    if "+" in body:
        resname, _, resnr = body.partition("+")
        return f"{resname}{resnr}"
    return body


def _node_id(prefix: str, key: str) -> str:
    """Build a node identifier that is valid in Mermaid / PyMOL."""
    return f"{prefix}_{_SAFE.sub('_', key)}"


def _iter_residue_pairs(records: Iterable[dict]):
    """Iterate over records, yielding (receptor key, donor key, type)."""
    for record in records:
        receptor = _residue_key(record.get("receptor") or {})
        ligand = _residue_key(record.get("ligand") or {})
        if not receptor or not ligand:
            continue
        yield receptor, ligand, record.get("type", "")


def build_mermaid(records: Sequence[dict], title: str = "Residue Interaction Network") -> str:
    """Build a Mermaid network graph.

    Nodes are grouped by chain into two ``subgraph`` blocks (receptor chain / ligand chain);
    edges are coloured by interaction type and labelled.

    Args:
        records: interaction records parsed from PLIP.
        title: graph title (written as a comment line before the graph).

    Returns:
        Mermaid markdown text (with a ```` ```mermaid ```` fence).
    """
    receptor_nodes: set[str] = set()
    ligand_nodes: set[str] = set()
    edges: list[tuple[str, str, str]] = []

    for receptor, ligand, itype in _iter_residue_pairs(records):
        receptor_nodes.add(receptor)
        ligand_nodes.add(ligand)
        edges.append((receptor, ligand, itype))

    def _sort_key(key: str):
        digits = "".join(ch for ch in key.split("+")[-1] if ch.isdigit())
        return (int(digits) if digits else 0, key)

    lines: list[str] = []
    lines.append("```mermaid")
    lines.append("flowchart LR")
    lines.append(f"    %% {title}")
    lines.append("    classDef default fill:#fff,stroke:#000,stroke-width:1px,color:#000;")
    lines.append("    classDef receptor fill:#e8f0fe,stroke:#4285f4,stroke-width:1px,color:#000;")
    lines.append("    classDef ligand fill:#fef7e0,stroke:#f9ab00,stroke-width:1px,color:#000;")
    lines.append("")

    lines.append('    subgraph RECEPTOR["Receptor Residues"]')
    for node in sorted(receptor_nodes, key=_sort_key):
        lines.append(f'        {_node_id("R", node)}["{_display(node)}"]:::receptor')
    lines.append("    end")
    lines.append("")

    lines.append('    subgraph LIGAND["Ligand Residues"]')
    for node in sorted(ligand_nodes, key=_sort_key):
        lines.append(f'        {_node_id("L", node)}["{_display(node)}"]:::ligand')
    lines.append("    end")
    lines.append("")

    # Write all edges first, then colour them with linkStyle <index> (Mermaid indexes linkStyle by edge order)
    for receptor, ligand, itype in edges:
        label = itype.replace("_", " ").title()
        lines.append(
            f'    {_node_id("R", receptor)} -.->|{label}| {_node_id("L", ligand)}'
        )
    lines.append("")

    for index, (_receptor, _ligand, itype) in enumerate(edges):
        color = INTERACTION_COLORS.get(itype, "#95a5a6")
        lines.append(f"    linkStyle {index} stroke:{color},stroke-width:1.5px;")

    lines.append("```")
    return "\n".join(lines) + "\n"


def build_pymol_script(
    records: Sequence[dict],
    structure: str = "model.pdb",
    output_image: str = "interaction_network.png",
) -> str:
    """Build a PyMOL annotation script.

    The script:

    1. loads the structure and shows it as cartoon;
    2. shows interacting residues as sticks, coloured by type;
    3. draws dashed lines between residues to show interactions;
    4. renders an output image.

    Args:
        records: interaction records.
        structure: path of the structure file (``load``-ed into PyMOL).
        output_image: path of the output image.

    Returns:
        PyMOL script text (can be executed with ``run``).
    """
    lines: list[str] = []
    lines.append("# PyMOL interaction annotation script (generated by the protein-interactions skill)")
    lines.append(f"load {structure}, model")
    lines.append("hide everything, model")
    lines.append("show cartoon, model")
    lines.append("set cartoon_transparency, 0.75")
    lines.append("set label_font_id, 7")
    lines.append("set dash_gap, 0.35")
    lines.append("set dash_radius, 0.09")
    lines.append("set ray_opaque_background, 1")
    lines.append("bg_color white")
    lines.append("")

    # Collect residues to annotate
    residue_selections: list[tuple[str, str, str]] = []
    for receptor, ligand, itype in _iter_residue_pairs(records):
        for key in (receptor, ligand):
            residue_selections.append((key, itype, "receptor" if key == receptor else "ligand"))

    seen: set[str] = set()
    unique: list[tuple[str, str]] = []
    for key, itype, _role in residue_selections:
        if key in seen:
            continue
        seen.add(key)
        unique.append((key, itype))

    lines.append("# --- Interacting residues (sticks) ---")
    for key, itype in unique:
        chain = key.split(":", 1)[0]
        body = key.split(":", 1)[-1]
        resname, _, resnr = body.partition("+")
        color = INTERACTION_STYLES.get(itype, ("grey", 2.0, 0.6))[0]
        sel = _node_id("res", key)
        lines.append(
            f"select {sel}, chain {chain} and resi {resnr} and resn {resname}"
        )
        lines.append(f"show sticks, {sel}")
        lines.append(f"color {color}, {sel}")
        lines.append(f'label {sel}, "{resname}{resnr}"')
    lines.append("")

    lines.append("# --- Interaction lines ---")
    edge_index = 0
    for receptor, ligand, itype in _iter_residue_pairs(records):
        edge_index += 1
        color = INTERACTION_STYLES.get(itype, ("grey", 2.0, 0.6))[0]
        rchain = receptor.split(":", 1)[0]
        rbody = receptor.split(":", 1)[-1]
        rname, _, rnum = rbody.partition("+")
        lchain = ligand.split(":", 1)[0]
        lbody = ligand.split(":", 1)[-1]
        lname, _, lnum = lbody.partition("+")
        lines.append(
            f"distance edge{edge_index}, "
            f"(chain {rchain} and resi {rnum} and resn {rname} and elem C), "
            f"(chain {lchain} and resi {lnum} and resn {lname} and elem C), "
            f"mode=2"
        )
        lines.append(f"set dash_color, {color}, edge{edge_index}")
        lines.append(f"hide labels, edge{edge_index}")
    lines.append("")

    lines.append("# --- Rendering ---")
    lines.append(f"png {output_image}, width=2400, height=1800, dpi=300, ray=1")
    lines.append("print('Interaction network image saved: %s' % 'residual_interaction_network.png')")
    return "\n".join(lines) + "\n"


def residue_statistics(records: Sequence[dict]) -> dict:
    """Residue-level interaction participation statistics.

    Returns:
        ``{"receptor": [...], "ligand": [...], "interaction_types": {...}}``,
        where receptor/ligand are lists of ``[{"key", "label", "count", "types"}]``
        sorted by participation count, highest first.
    """
    receptor_counts: dict[str, dict] = {}
    ligand_counts: dict[str, dict] = {}
    type_counts: dict[str, int] = {}

    for record in records:
        itype = record.get("type", "unknown")
        type_counts[itype] = type_counts.get(itype, 0) + 1
        receptor = _residue_key(record.get("receptor") or {})
        ligand = _residue_key(record.get("ligand") or {})
        for key, bucket in ((receptor, receptor_counts), (ligand, ligand_counts)):
            if not key:
                continue
            entry = bucket.setdefault(key, {"count": 0, "types": set()})
            entry["count"] += 1
            entry["types"].add(itype)

    def _materialise(bucket: dict) -> list[dict]:
        items = [
            {
                "key": key,
                "label": _display(key),
                "count": entry["count"],
                "types": sorted(entry["types"]),
            }
            for key, entry in bucket.items()
        ]
        items.sort(key=lambda item: (-item["count"], item["label"]))
        return items

    return {
        "receptor": _materialise(receptor_counts),
        "ligand": _materialise(ligand_counts),
        "interaction_types": type_counts,
    }


def _main(argv: Optional[list[str]] = None) -> int:
    """Command-line entry point: parse a PLIP report and write the network graph."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="interaction_network", description="Interaction network graph generation (command-line self-check)"
    )
    parser.add_argument("input", help="path to PLIP report.xml")
    parser.add_argument("--mermaid", metavar="PATH", help="write the Mermaid graph")
    parser.add_argument("--pymol", metavar="PATH", help="write the PyMOL script")
    args = parser.parse_args(argv)

    report = parse_plip_xml(args.input)
    records = report["interactions"]

    stats = residue_statistics(records)
    logger.info("Total interactions: %d", report["summary"]["total"])
    for key, value in stats["interaction_types"].items():
        logger.info("  %-26s %d", key, value)

    if args.mermaid:
        Path(args.mermaid).write_text(build_mermaid(records), encoding="utf-8")
        logger.info("Wrote %s", args.mermaid)
    if args.pymol:
        Path(args.pymol).write_text(
            build_pymol_script(records, structure=report["source"]), encoding="utf-8"
        )
        logger.info("Wrote %s", args.pymol)
    return 0


if __name__ == "__main__":
    sys.exit(_main())
