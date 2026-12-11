#!/usr/bin/env python3
"""PLIP report (XML) parser — pure standard-library implementation.

In ``--xml`` mode PLIP (Protein-Ligand Interaction Profiler) writes an
XML report describing all interactions. This module parses that report with ``xml.etree.ElementTree``
and flattens the nested site / pocket / ligand / residue structure into interaction records.

Typical structure of a PLIP XML report::

    <report>
      <addhydrogen>
        <add hydrogen="1" atom="15" type="polar" charge_group="0"/>
      </addhydrogen>
      <interactions>
        <hydrogen_bonds>
          <hydrogen_bond id="1" onf="A:ARG102:NE" onp="A:TYR93:OH"
                         distance="2.9" distance_h_a="1.9" angle="163.5"
                         donor_type="Protein" acceptor_type="Protein" d_h_a="H"/>
          ...
        </hydrogen_bonds>
        <salt_bridges>
          <salt_bridge id="1" onf="A:ARG102:NE" onp="A:ASP23:OD1" distance="2.8" .../>
        </salt_bridges>
        <hydrophobic_interactions>
          <hydrophobic_interaction id="1" onf="A:LEU5" onp="LIG:1" distance="3.9" .../>
        </hydrophobic_interactions>
        <pi_stacks>
          <pi_stack id="1" onf="A:TYR93" onp="LIG:1" distance="3.5" type="parallel" .../>
        </pi_stacks>
        <pi_cation_interactions>...</pi_cation_interactions>
        <water_bridges>...</water_bridges>
        <halogen_bonds>...</halogen_bonds>
        <metal_complexes>...</metal_complexes>
      </interactions>
    </report>

PLIP also has an **older "tabular" XML** (the kind handled by `05_extract_residues.py`),
which puts residue information in child elements ``<resnr>`` / ``<restype>`` / ``<reschain>``.
This module **supports both formats**:

- ``new``: newer attribute style (``onf`` / ``onp`` encode "chain:resname+resnr:atom")
- ``legacy``: older child-element style (``resnr`` / ``restype`` / ``reschain`` +
  ``resnr_lig`` / ``restype_lig`` / ``reschain_lig``)

Usage:
    from plip_parser import parse_plip_xml
    report = parse_plip_xml("report.xml")
    print(report["summary"])
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Optional, Union

__all__ = [
    "PLIP_INTERACTION_TYPES",
    "INTERACTION_LABELS",
    "parse_plip_xml",
    "parse_residue_label",
    "summarize_interactions",
]

# Interaction types in a PLIP report (by XML tag name)
PLIP_INTERACTION_TYPES = (
    "salt_bridges",
    "hydrophobic_interactions",
    "hydrogen_bonds",
    "pi_cation_interactions",
    "pi_stacks",
    "water_bridges",
    "halogen_bonds",
    "metal_complexes",
)

# Tag -> human-readable name
INTERACTION_LABELS = {
    "salt_bridges": "Salt Bridge",
    "hydrophobic_interactions": "Hydrophobic Interaction",
    "hydrogen_bonds": "Hydrogen Bond",
    "pi_cation_interactions": "Pi-Cation Interaction",
    "pi_stacks": "Pi-Stack Interaction",
    "water_bridges": "Water Bridge",
    "halogen_bonds": "Halogen Bond",
    "metal_complexes": "Metal Complex",
}

# In the newer XML, the child tag that holds a single interaction for each type
_ITEM_TAGS = {
    "salt_bridges": "salt_bridge",
    "hydrophobic_interactions": "hydrophobic_interaction",
    "hydrogen_bonds": "hydrogen_bond",
    "pi_cation_interactions": "pi_cation_interaction",
    "pi_stacks": "pi_stack",
    "water_bridges": "water_bridge",
    "halogen_bonds": "halogen_bond",
    "metal_complexes": "metal_complex",
}


def parse_residue_label(label: Optional[str]) -> dict:
    """Parse PLIP ``onf`` / ``onp`` residue labels.

    PLIP uses two label formats:

    - **protein residue** ``chain:RESNAME+resnr:atom``, e.g. ``A:ARG+102:NE``;
    - **ligand / hetero residue** ``RESNAME:resnr:atom``, e.g. ``LIG:1:CL1``
      (ligands have no chain identifier and no plus-separated residue name; the residue number follows the colon directly).

    Args:
        label: raw PLIP label string.

    Returns:
        ``{"chain", "resname", "resnr", "atom", "raw", "is_ligand"}``;
        fields that cannot be parsed are None.
    """
    result: dict[str, Any] = {
        "chain": None,
        "resname": None,
        "resnr": None,
        "atom": None,
        "is_ligand": False,
        "raw": label or "",
    }
    if not label:
        return result

    text = label.strip()
    # Strip a possible distance suffix (e.g. "A:ARG+102:NE (3.2)")
    if " (" in text:
        text = text.split(" (", 1)[0].strip()

    parts = [p for p in text.split(":")]
    # Strip trailing empty fields ("A:ARG+102:" form)
    while parts and not parts[-1].strip():
        parts.pop()

    if not parts:
        return result

    head = parts[0].strip()
    middle = parts[1].strip() if len(parts) >= 2 else ""
    atom = parts[2].strip() if len(parts) >= 3 else None

    if "+" in middle:
        # Protein format: A:ARG+102:NE
        result["chain"] = head or None
        resname, _, resnr = middle.partition("+")
        result["resname"] = resname.strip() or None
        result["resnr"] = resnr.strip() or None
    elif "+" in head:
        # Variant of the form A+ARG:102
        chain, _, resname = head.partition("+")
        result["chain"] = chain.strip() or None
        result["resname"] = resname.strip() or None
        result["resnr"] = middle or None
    else:
        # Ligand format: LIG:1[:CL1]
        result["is_ligand"] = True
        result["resname"] = head or None
        result["resnr"] = middle or None

    if atom:
        result["atom"] = atom

    return result


def _legacy_item_to_record(tag: str, element: ET.Element) -> dict:
    """Convert an older-XML child-element interaction into a unified record."""
    def text_of(name: str) -> str:
        node = element.find(name)
        return (node.text or "").strip() if node is not None and node.text else ""

    receptor = {
        "resnr": text_of("resnr"),
        "restype": text_of("restype"),
        "reschain": text_of("reschain"),
        "atom": text_of("atomid") or text_of("atom"),
    }
    ligand = {
        "resnr": text_of("resnr_lig"),
        "restype": text_of("restype_lig"),
        "reschain": text_of("reschain_lig"),
        "atom": text_of("atomid_lig") or text_of("atom_lig"),
    }
    return {
        "type": tag,
        "type_label": INTERACTION_LABELS.get(tag, tag),
        "receptor": receptor,
        "ligand": ligand,
        "distance": text_of("distance"),
        "angle": text_of("angle"),
        "extra": {},
    }


def _new_item_to_record(tag: str, element: ET.Element) -> dict:
    """Convert a newer-XML attribute-style interaction into a unified record."""
    attrib = element.attrib
    receptor = parse_residue_label(attrib.get("onf"))
    ligand = parse_residue_label(attrib.get("onp"))

    extra = {
        key: value
        for key, value in attrib.items()
        if key
        not in (
            "id",
            "onf",
            "onp",
            "distance",
            "distance_h_a",
            "distance_h_b",
            "angle",
            "angle_h_a",
            "angle_h_b",
            "donor_type",
            "acceptor_type",
            "d_h_a",
            "protdist",
        )
    }
    return {
        "type": tag,
        "type_label": INTERACTION_LABELS.get(tag, tag),
        "receptor": receptor,
        "ligand": ligand,
        "distance": attrib.get("distance", ""),
        "angle": attrib.get("angle", ""),
        "distance_h_a": attrib.get("distance_h_a", ""),
        "donor_type": attrib.get("donor_type", ""),
        "acceptor_type": attrib.get("acceptor_type", ""),
        "extra": extra,
    }


def parse_plip_xml(path: Union[str, Path]) -> dict:
    """Parse a PLIP XML report.

    Args:
        path: path to the ``report.xml`` produced by PLIP.

    Returns:
        A dictionary with the keys:

        - ``interactions``: flat list of interaction records
        - ``by_type``: records grouped by type
        - ``summary``: counts per type and total
        - ``source``: source file path
        - ``format``: ``new`` or ``legacy``

    Raises:
        FileNotFoundError: the report file does not exist.
        ValueError: the XML cannot be parsed.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"PLIP report not found: {p}")

    try:
        tree = ET.parse(p)
    except ET.ParseError as exc:
        raise ValueError(f"Failed to parse PLIP XML: {p}: {exc}") from exc
    root = tree.getroot()

    records: list[dict] = []

    # Look for the <interactions> container first; newer reports always have it
    container = root.find("interactions")
    if container is None:
        container = root

    fmt = "new"
    for tag in PLIP_INTERACTION_TYPES:
        group = container.find(tag)
        if group is None:
            continue
        item_tag = _ITEM_TAGS.get(tag)
        items = group.findall(item_tag) if item_tag else []
        if items:
            for element in items:
                records.append(_new_item_to_record(tag, element))
        else:
            # Older format: direct children have no common tag name, so decide by content
            for element in group:
                if not isinstance(element.tag, str):
                    continue
                record = _legacy_item_to_record(tag, element)
                if any(record["receptor"].values()) or any(record["ligand"].values()):
                    records.append(record)
                    fmt = "legacy"

    by_type: dict[str, list[dict]] = {tag: [] for tag in PLIP_INTERACTION_TYPES}
    for record in records:
        by_type.setdefault(record["type"], []).append(record)

    summary = summarize_interactions(records)
    return {
        "interactions": records,
        "by_type": by_type,
        "summary": summary,
        "source": str(p),
        "format": fmt,
    }


def summarize_interactions(records: list[dict]) -> dict:
    """Count interactions.

    Returns:
        A dictionary with counts per type and ``total``.
    """
    summary = {tag: 0 for tag in PLIP_INTERACTION_TYPES}
    for record in records:
        summary[record["type"]] = summary.get(record["type"], 0) + 1
    summary["total"] = len(records)
    return summary


def _main(argv: Optional[list[str]] = None) -> int:
    """Command-line entry point: parse a PLIP report and print a summary."""
    import argparse
    import json

    parser = argparse.ArgumentParser(
        prog="plip_parser", description="PLIP XML report parser (command-line self-check)"
    )
    parser.add_argument("input", help="path to PLIP report.xml")
    parser.add_argument("--json", action="store_true", help="print all records as JSON")
    args = parser.parse_args(argv)

    report = parse_plip_xml(args.input)
    logger.info("Format: %s, total interactions: %d", report["format"], report["summary"]["total"])
    for tag, count in report["summary"].items():
        if tag == "total":
            continue
        logger.info("  %-26s %d", tag, count)
    if args.json:
        logger.info("%s", json.dumps(report["interactions"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
    from bioagent_core import get_logger

    logger = get_logger("bioagent.protein-interactions")
    sys.exit(_main())
