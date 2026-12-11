#!/usr/bin/env python3
"""Entry point for protein interaction analysis.

Workflow:

1. **Optional** — choose the best model from an AlphaFold DB zip package by confidence
   (:mod:`alphafold_models`, ranks by pTM / ipTM / mean pLDDT);
2. **Optional** — run PLIP to compute protein-ligand interactions (requires ``plip``);
3. **Parse** — parse PLIP's ``report.xml`` with the pure standard-library ``xml.etree``,
   extracting interaction records at site / pocket / ligand / residue level
   (:mod:`plip_parser`);
4. **Summarise** — aggregate the interaction distribution by type and by residue;
5. **Visualise** — build a Mermaid residue interaction network and a PyMOL annotation script
   (:mod:`interaction_network`).

Examples::

    # Parse an existing PLIP report
    python analyze_interactions.py --input report.xml --output results/

    # Choose the best model from an AlphaFold zip and run PLIP
    python analyze_interactions.py --input AF-P69905-F1.zip --output results/ --run-plip

    # Statistics and figures only
    python analyze_interactions.py --input report.xml --output results/ \
        --format both --make-mermaid --make-pymol
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from typing import Optional

from alphafold_models import select_best_model, summarize_confidence  # noqa: E402
from bioagent_core import SkillError, cli_parser, get_logger, write_csv  # noqa: E402
from bioagent_core.cli import run_cli  # noqa: E402
from interaction_network import (  # noqa: E402
    build_mermaid,
    build_pymol_script,
    residue_statistics,
)
from plip_parser import INTERACTION_LABELS, parse_plip_xml  # noqa: E402

LOGGER = get_logger("bioagent.protein-interactions")
SKILL_NAME = "protein-interactions"


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = cli_parser(
        prog=SKILL_NAME,
        description="Protein interaction analysis: AlphaFold model selection, PLIP report parsing and network graphs",
        skill=SKILL_NAME,
    )
    parser.add_argument(
        "--input",
        required=True,
        metavar="PATH",
        help="PLIP report.xml, an AlphaFold zip package, or a directory containing report.xml",
    )
    parser.add_argument("--output", metavar="DIR", help="output directory (default: results/ from the configuration)")
    parser.add_argument(
        "--run-plip",
        action="store_true",
        help="run PLIP on the input structure file (requires the plip executable)",
    )
    parser.add_argument("--plip-structure", metavar="PATH", help="structure file (PDB) to run PLIP on")
    parser.add_argument("--plip-executable", metavar="PATH", help="path to the PLIP executable")
    parser.add_argument("--plip-timeout", type=int, default=600, help="PLIP timeout in seconds (default 600)")
    parser.add_argument(
        "--make-mermaid", action="store_true", help="generate the Mermaid interaction network graph"
    )
    parser.add_argument("--make-pymol", action="store_true", help="generate the PyMOL annotation script")
    parser.add_argument(
        "--format",
        choices=("json", "csv", "both"),
        default="both",
        help="output format (default both)",
    )
    parser.add_argument("--top-residues", type=int, default=10, help="number of hotspot residues to show")
    return parser


def _resolve_output_dir(output: Optional[str]) -> Path:
    """Resolve the output directory."""
    from bioagent_core import get_config

    config = get_config()
    if output:
        path = Path(output).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
    else:
        path = config.output_dir
    path.mkdir(parents=True, exist_ok=True)
    return path


def _find_plip_executable(explicit: Optional[str] = None) -> Optional[str]:
    """Find the PLIP executable."""
    if explicit:
        return explicit if Path(explicit).exists() else None
    return shutil.which("plip")


def _run_plip(structure: Path, output_dir: Path, timeout: int = 600) -> Path:
    """Run PLIP on a structure and return the path to report.xml.

    Raises:
        SkillError: PLIP is unavailable or fails.
    """
    executable = _find_plip_executable()
    if not executable:
        raise SkillError(
            "plip executable not found. Run `pip install plip` or `conda install -c conda-forge plip` first, "
            "or provide an existing report.xml."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        executable,
        "-f",
        str(structure),
        "--inter",
        "A",
        "-v",
        "-t",
        "-x",
        "-y",
        "-o",
        str(output_dir),
    ]
    LOGGER.info("Running PLIP: %s", " ".join(cmd))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise SkillError(f"PLIP timed out ({timeout}s)") from exc
    except OSError as exc:
        raise SkillError(f"PLIP failed: {exc}") from exc

    if proc.returncode != 0:
        raise SkillError(f"PLIP returned non-zero exit code {proc.returncode}: {proc.stderr[:500]}")

    report = output_dir / "report.xml"
    if not report.exists():
        candidates = sorted(output_dir.rglob("report.xml"))
        if not candidates:
            raise SkillError("PLIP did not produce report.xml")
        report = candidates[0]
    return report


def _collect_reports(input_path: Path) -> list[Path]:
    """Collect the PLIP report files in the input."""
    if input_path.is_dir():
        reports = sorted(input_path.rglob("report.xml"))
        if not reports:
            raise SkillError(f"no report.xml found under {input_path}")
        return reports
    if input_path.is_file():
        if input_path.suffix.lower() == ".xml":
            return [input_path]
        raise SkillError(f"input is not an XML file: {input_path}")
    raise SkillError(f"input path does not exist: {input_path}")


def _records_to_rows(records: list[dict]) -> list[dict]:
    """Turn interaction records into flat table rows."""
    rows = []
    for record in records:
        receptor = record.get("receptor") or {}
        ligand = record.get("ligand") or {}
        rows.append(
            {
                "interaction_type": record.get("type", ""),
                "interaction_label": record.get("type_label", ""),
                "receptor_chain": receptor.get("reschain") or receptor.get("chain") or "",
                "receptor_resname": receptor.get("restype") or receptor.get("resname") or "",
                "receptor_resnr": receptor.get("resnr") or "",
                "receptor_atom": receptor.get("atom") or "",
                "ligand_chain": ligand.get("reschain") or ligand.get("chain") or "",
                "ligand_resname": ligand.get("restype") or ligand.get("resname") or "",
                "ligand_resnr": ligand.get("resnr") or "",
                "ligand_atom": ligand.get("atom") or "",
                "distance": record.get("distance", ""),
                "angle": record.get("angle", ""),
            }
        )
    return rows


def _build_summary(report: dict, records: list[dict]) -> dict:
    """Build summary statistics."""
    stats = residue_statistics(records)
    type_counter = Counter(record.get("type", "") for record in records)
    return {
        "total": len(records),
        "by_type": {label: type_counter.get(tag, 0) for tag, label in INTERACTION_LABELS.items()},
        "by_type_raw": dict(type_counter),
        "top_receptor_residues": stats["receptor"][:10],
        "top_ligand_residues": stats["ligand"][:10],
        "xml_format": report.get("format"),
        "source": report.get("source"),
    }


def analyze_report(
    xml_path: Path,
    output_dir: Path,
    make_mermaid: bool = False,
    make_pymol: bool = False,
    structure: Optional[str] = None,
) -> dict:
    """Parse a single PLIP report and write the results.

    Args:
        xml_path: path to report.xml.
        output_dir: output directory.
        make_mermaid: whether to generate the Mermaid graph.
        make_pymol: whether to generate the PyMOL script.
        structure: structure path to load in the PyMOL script.

    Returns:
        Result dictionary with ``summary`` and ``interactions``.
    """
    report = parse_plip_xml(xml_path)
    records = report["interactions"]
    summary = _build_summary(report, records)

    stem = xml_path.parent.name or xml_path.stem
    written: list[str] = []

    if make_mermaid:
        md_path = output_dir / f"{stem}_interaction_network.md"
        md_path.write_text(build_mermaid(records, title=stem), encoding="utf-8")
        written.append(str(md_path))
        LOGGER.info("Wrote Mermaid network graph %s", md_path)

    if make_pymol:
        pml_path = output_dir / f"{stem}_annotation.pml"
        pml_path.write_text(
            build_pymol_script(records, structure=structure or str(xml_path)),
            encoding="utf-8",
        )
        written.append(str(pml_path))
        LOGGER.info("Wrote PyMOL script %s", pml_path)

    return {
        "structure_name": stem,
        "summary": summary,
        "interactions": records,
        "files": written,
    }


def _write_outputs(results: list[dict], output_dir: Path, fmt: str) -> list[str]:
    """Write the summary JSON and the residue-level CSV."""
    written: list[str] = []

    if fmt in ("json", "both"):
        json_path = output_dir / "interaction_analysis.json"
        payload = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "n_structures": len(results),
            "structures": results,
        }
        json_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        written.append(str(json_path))
        LOGGER.info("Wrote %s", json_path)

    if fmt in ("csv", "both"):
        all_rows: list[dict] = []
        for item in results:
            for row in _records_to_rows(item["interactions"]):
                row = {"structure": item["structure_name"], **row}
                all_rows.append(row)
        if all_rows:
            csv_path = output_dir / "interactions_residue_level.csv"
            write_csv(all_rows, csv_path)
            written.append(str(csv_path))
            LOGGER.info("Wrote %s", csv_path)

    return written


def main(args: argparse.Namespace) -> int:
    """Main entry point."""
    input_path = Path(args.input).expanduser()
    if not input_path.is_absolute():
        input_path = Path.cwd() / input_path
    output_dir = _resolve_output_dir(args.output)

    results: list[dict] = []

    # --- Case 1: input is an AlphaFold zip; choose a model first, then run PLIP ---
    if input_path.is_file() and input_path.suffix.lower() == ".zip":
        LOGGER.info("AlphaFold zip package detected; choosing the best model by confidence")
        best = select_best_model(input_path)
        if best is None:
            raise SkillError("no usable model file found in the zip")
        LOGGER.info(
            "Best model: %s (model_%s, score=%.3f)",
            best["model_member"],
            best["model_index"],
            best["score"],
        )
        conf_summary = summarize_confidence(best["confidence"])

        structure_path: Optional[Path] = None
        if args.run_plip:
            if not args.plip_structure:
                raise SkillError("with zip input, --plip-structure must specify the structure file")
            structure_path = Path(args.plip_structure)
            plip_dir = output_dir / best.get("folder", "model")
            report_path = _run_plip(structure_path, plip_dir, timeout=args.plip_timeout)
            item = analyze_report(
                report_path,
                output_dir,
                make_mermaid=args.make_mermaid,
                make_pymol=args.make_pymol,
                structure=str(structure_path),
            )
            item["alphafold"] = {
                "model_member": best["model_member"],
                "model_index": best["model_index"],
                "score": best["score"],
                "confidence": conf_summary,
            }
            results.append(item)
        else:
            # PLIP not run: output only the model selection
            LOGGER.warning("--run-plip not given; writing best-model information only")
            results.append(
                {
                    "structure_name": best.get("folder", "model"),
                    "summary": {"total": 0, "by_type": {}, "by_type_raw": {}},
                    "interactions": [],
                    "files": [],
                    "alphafold": {
                        "model_member": best["model_member"],
                        "model_index": best["model_index"],
                        "score": best["score"],
                        "confidence": conf_summary,
                    },
                }
            )

    # --- Case 2: input is an XML report or a directory containing reports ---
    else:
        if args.run_plip:
            if not args.plip_structure:
                raise SkillError("--run-plip also requires --plip-structure")
            structure_path = Path(args.plip_structure)
            report_path = _run_plip(structure_path, output_dir, timeout=args.plip_timeout)
            reports = [report_path]
        else:
            reports = _collect_reports(input_path)

        for report_path in reports:
            item = analyze_report(
                report_path,
                output_dir,
                make_mermaid=args.make_mermaid,
                make_pymol=args.make_pymol,
                structure=str(args.plip_structure) if args.plip_structure else None,
            )
            results.append(item)

    if not results:
        raise SkillError("no data to analyse")

    written = _write_outputs(results, output_dir, args.format)

    total = sum(item["summary"]["total"] for item in results)
    LOGGER.info("Done: %d report(s), %d interaction(s) in total", len(results), total)
    for item in results:
        by_type = item["summary"]["by_type"]
        active = {k: v for k, v in by_type.items() if v}
        LOGGER.info(
            "  %s: %s",
            item["structure_name"],
            ", ".join(f"{k}={v}" for k, v in active.items()) or "no interactions",
        )
    for path in written:
        LOGGER.info("Output: %s", path)
    return 0


if __name__ == "__main__":
    sys.exit(run_cli(main, parser=_build_parser(), skill=SKILL_NAME, version="1.0.0"))
