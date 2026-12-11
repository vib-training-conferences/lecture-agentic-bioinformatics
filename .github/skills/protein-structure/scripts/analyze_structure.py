#!/usr/bin/env python3
"""Entry point for protein structure analysis: PDB parsing → geometry → secondary structure → metadata.

Features:

1. **Pure-Python PDB parsing** (no BioPython): parses ATOM / HETATM records,
   builds a chain-residue-atom hierarchy and counts element composition;
2. **Geometry**: radius of gyration Rg (mass-weighted), gyration-tensor principal axes,
   shape descriptors (anisotropy / rod coefficient), instantaneous dipole moment, end-to-end distance, bounding box;
3. **Secondary structure**: uses external DSSP (mkdssp) first; if unavailable, falls back to the built-in
   simplified DSSP implementation (Kabsch-Sander hydrogen-bond energy + φ/ψ range rules);
4. **UniProt metadata**: optional; fetches protein name, organism, length and function annotation for an accession
   from ``rest.uniprot.org`` (network access only when explicitly enabled).

Examples::

    # Parse a single structure and write a JSON report
    python analyze_structure.py --input 1crn.pdb --output results/

    # Secondary structure only, forcing the built-in implementation
    python analyze_structure.py --input 1crn.pdb --output results/ --dssp-method builtin

    # Process a directory in batch with UniProt annotation
    python analyze_structure.py --input pdb_dir/ --output results/ --query-uniprot
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from typing import Optional

from bioagent_core import SkillError, cli_parser, get_config, get_logger, write_csv  # noqa: E402
from bioagent_core.cli import run_cli  # noqa: E402
from geometry import (  # noqa: E402
    bounding_box,
    end_to_end_distance,
    instantaneous_dipole,
    radius_of_gyration,
    shape_descriptors,
)
from pdb_parser import parse_pdb_file  # noqa: E402
from secondary_structure import (  # noqa: E402
    assign_secondary_structure,
    find_dssp_executable,
    run_external_dssp,
)

LOGGER = get_logger("bioagent.protein-structure")

SKILL_NAME = "protein-structure"

__all__ = ["analyze_structure", "main"]


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser with the analysis options."""
    parser = cli_parser(
        prog=SKILL_NAME,
        description="Protein structure analysis: PDB parsing, geometry, secondary-structure assignment and UniProt annotation",
        skill=SKILL_NAME,
    )
    parser.add_argument("--input", required=True, metavar="PATH", help="PDB file or directory containing PDB files")
    parser.add_argument("--output", metavar="DIR", help="output directory (default: results/ from the configuration)")
    parser.add_argument(
        "--dssp-method",
        choices=("auto", "external", "builtin"),
        default="auto",
        help="secondary-structure method: auto prefers external DSSP, external forces it, builtin uses the built-in implementation",
    )
    parser.add_argument("--dssp-executable", metavar="PATH", help="path to the DSSP executable")
    parser.add_argument(
        "--hbond-energy",
        type=float,
        default=-0.5,
        help="maximum energy for a hydrogen bond in the built-in DSSP (kcal/mol, default -0.5)",
    )
    parser.add_argument(
        "--model",
        type=int,
        default=1,
        help="which model to use (1-based, default 1)",
    )
    parser.add_argument("--query-uniprot", action="store_true", help="query UniProt metadata over the network")
    parser.add_argument(
        "--format",
        choices=("json", "csv", "both"),
        default="both",
        help="output format (default both)",
    )
    parser.add_argument("--max-files", type=int, default=0, help="maximum number of files to process (0 = no limit)")
    parser.add_argument("--quiet-summary", action="store_true", help="do not log per-structure details")
    return parser


def _resolve_output_dir(output: Optional[str]) -> Path:
    """Resolve the output directory (command line > configuration > current directory)."""
    config = get_config()
    if output:
        path = Path(output).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
    else:
        path = config.output_dir
    path.mkdir(parents=True, exist_ok=True)
    return path


def _collect_pdb_files(input_path: Path, max_files: int) -> list[Path]:
    """Collect the list of PDB files to process."""
    if input_path.is_dir():
        files = sorted(
            [p for p in input_path.rglob("*") if p.suffix.lower() in (".pdb", ".ent")]
        )
    elif input_path.is_file():
        files = [input_path]
    else:
        raise SkillError(f"input path does not exist: {input_path}")
    if max_files and max_files > 0:
        files = files[:max_files]
    return files


def _second_structure_for(
    pdb_path: Path,
    structure,
    method: str,
    executable: Optional[str],
    min_hbond_energy: float,
) -> Optional[dict]:
    """Compute secondary structure with the chosen method."""
    if method in ("auto", "external"):
        exe = executable or find_dssp_executable()
        if exe:
            result = run_external_dssp(pdb_path, executable=exe)
            if result:
                LOGGER.info("%s: using external DSSP (%s)", pdb_path.name, exe)
                return result
            if method == "external":
                LOGGER.warning("%s: external DSSP failed", pdb_path.name)
                return None
        elif method == "external":
            LOGGER.warning("%s: DSSP executable not found", pdb_path.name)
            return None
        LOGGER.info("%s: external DSSP not found, falling back to the built-in implementation", pdb_path.name)

    result = assign_secondary_structure(
        structure, min_hbond_energy=min_hbond_energy, use_hbond_pattern=True
    )
    LOGGER.info(
        "%s: built-in DSSP done (helix %.1f%%, sheet %.1f%%, coil %.1f%%)",
        pdb_path.name,
        result["statistics"]["helix_pct"],
        result["statistics"]["sheet_pct"],
        result["statistics"]["coil_pct"],
    )
    return result


def analyze_structure(
    pdb_path: Path,
    dssp_method: str = "auto",
    dssp_executable: Optional[str] = None,
    min_hbond_energy: float = -0.5,
    model_index: int = 1,
    query_uniprot: bool = False,
) -> dict:
    """Analyse a single PDB structure and return a structured result dictionary.

    Args:
        pdb_path: path to the PDB file.
        dssp_method: ``auto`` / ``external`` / ``builtin``.
        dssp_executable: path to the external DSSP executable.
        min_hbond_energy: hydrogen-bond energy threshold of the built-in DSSP.
        model_index: model number to use (1-based).
        query_uniprot: whether to query UniProt metadata over the network.

    Returns:
        A dictionary with ``structure`` (parse summary), ``geometry``, ``secondary_structure``,
        ``statistics``.
    """
    structure = parse_pdb_file(pdb_path)
    if not structure.models or structure.n_atoms == 0:
        raise SkillError(f"{pdb_path.name}: no atom records parsed")

    if model_index > 1:
        if model_index > structure.n_models:
            LOGGER.warning(
                "%s: only %d model(s), falling back to model 1", pdb_path.name, structure.n_models
            )
        else:
            structure.models = [structure.models[model_index - 1]]

    atoms = structure.atoms()
    residues = structure.residues()

    geometry = {
        "radius_of_gyration": radius_of_gyration(atoms),
        "shape": shape_descriptors(atoms),
        "dipole": instantaneous_dipole(atoms),
        "end_to_end_distance": end_to_end_distance(atoms),
        "bounding_box": bounding_box(atoms),
    }

    ss_result = _second_structure_for(
        pdb_path, structure, dssp_method, dssp_executable, min_hbond_energy
    )

    chains = []
    for chain in structure.model.chains:
        chains.append(
            {
                "chain_id": chain.chain_id,
                "n_residues": chain.n_residues,
                "n_atoms": chain.n_atoms,
                "sequence": chain.sequence(),
                "ca_count": sum(1 for r in chain if r.get("CA") is not None),
            }
        )

    result = {
        "structure_id": structure.structure_id,
        "source_file": str(pdb_path),
        "analyzed_at": datetime.now().isoformat(timespec="seconds"),
        "structure": structure.summary(),
        "chains": chains,
        "geometry": geometry,
        "secondary_structure": (ss_result or {}).get("secondary_structure", []),
        "ss_statistics": (ss_result or {}).get("statistics", {}),
        "dssp_method": (ss_result or {}).get("method", "none"),
        "residue_types": _residue_type_counts(residues),
    }

    if query_uniprot:
        result["uniprot"] = _query_uniprot(pdb_path.stem)
    else:
        result["uniprot"] = None

    return result


def _residue_type_counts(residues) -> dict:
    """Count the residue type distribution."""
    counts: dict[str, int] = {}
    for residue in residues:
        counts[residue.res_name] = counts.get(residue.res_name, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def _query_uniprot(accession: str) -> Optional[dict]:
    """Query metadata by file name (usually the UniProt accession)."""
    try:
        from uniprot_client import fetch_uniprot_entries
    except ImportError as exc:  # pragma: no cover
        LOGGER.warning("cannot import uniprot_client: %s", exc)
        return None
    rows = fetch_uniprot_entries([accession])
    return rows[0] if rows else None


def _write_outputs(results: list[dict], output_dir: Path, fmt: str) -> list[str]:
    """Write the results as JSON / CSV files and return the list of file paths."""
    written: list[str] = []

    if fmt in ("json", "both"):
        json_path = output_dir / "structure_analysis.json"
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
        rows = []
        for item in results:
            struct = item.get("structure", {})
            geom = item.get("geometry", {})
            rg = geom.get("radius_of_gyration", {})
            shape = geom.get("shape", {})
            stats = item.get("ss_statistics", {})
            rows.append(
                {
                    "structure_id": item.get("structure_id", ""),
                    "source_file": item.get("source_file", ""),
                    "n_models": struct.get("n_models", 0),
                    "n_chains": struct.get("n_chains", 0),
                    "n_residues": struct.get("n_residues", 0),
                    "n_atoms": struct.get("n_atoms", 0),
                    "seq_length": struct.get("seq_length", 0),
                    "rg_angstrom": round(rg.get("rg", 0.0), 3),
                    "rg_ca": round(rg["rg_ca"], 3) if rg.get("rg_ca") else "",
                    "shape_class": shape.get("shape_class", ""),
                    "asphericity": round(shape.get("asphericity", 0.0), 4),
                    "dipole_debye": round(geom.get("dipole", {}).get("magnitude", 0.0), 3),
                    "helix_pct": stats.get("helix_pct", 0.0),
                    "sheet_pct": stats.get("sheet_pct", 0.0),
                    "coil_pct": stats.get("coil_pct", 0.0),
                    "dssp_method": item.get("dssp_method", ""),
                    "protein_name": (item.get("uniprot") or {}).get("protein_name", ""),
                    "organism": (item.get("uniprot") or {}).get("organism_name", ""),
                }
            )
        if rows:
            csv_path = output_dir / "structure_analysis.csv"
            write_csv(rows, csv_path)
            written.append(str(csv_path))
            LOGGER.info("Wrote %s", csv_path)

    return written


def main(args: argparse.Namespace) -> int:
    """Main entry point; returns the exit code."""
    input_path = Path(args.input).expanduser()
    if not input_path.is_absolute():
        input_path = Path.cwd() / input_path
    output_dir = _resolve_output_dir(args.output)

    files = _collect_pdb_files(input_path, args.max_files)
    if not files:
        raise SkillError(f"no PDB files found under {input_path}")
    LOGGER.info("%d structure file(s) to process", len(files))

    results: list[dict] = []
    failures: list[tuple[str, str]] = []
    for pdb_file in files:
        try:
            result = analyze_structure(
                pdb_file,
                dssp_method=args.dssp_method,
                dssp_executable=args.dssp_executable,
                min_hbond_energy=args.hbond_energy,
                model_index=args.model,
                query_uniprot=args.query_uniprot,
            )
        except Exception as exc:  # noqa: BLE001
            LOGGER.warning("Analysis of %s failed: %s", pdb_file.name, exc)
            failures.append((pdb_file.name, str(exc)))
            continue
        results.append(result)
        if not args.quiet_summary:
            stats = result.get("ss_statistics", {})
            rg = result["geometry"]["radius_of_gyration"]
            LOGGER.info(
                "%s: %d chain(s) / %d residue(s) / %d atom(s), Rg=%.2f Å, helix %.1f%%",
                result["structure_id"],
                result["structure"]["n_chains"],
                result["structure"]["n_residues"],
                result["structure"]["n_atoms"],
                rg.get("rg", 0.0),
                stats.get("helix_pct", 0.0),
            )

    if not results:
        raise SkillError("no structure was analysed successfully")

    written = _write_outputs(results, output_dir, args.format)

    LOGGER.info("Done: %d succeeded / %d failed", len(results), len(failures))
    for name, reason in failures:
        LOGGER.warning("Failed %s: %s", name, reason)
    for path in written:
        LOGGER.info("Output: %s", path)
    return 0


if __name__ == "__main__":
    sys.exit(run_cli(main, parser=_build_parser(), skill=SKILL_NAME, version="1.0.0"))
