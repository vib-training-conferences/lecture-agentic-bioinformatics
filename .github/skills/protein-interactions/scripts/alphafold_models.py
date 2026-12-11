#!/usr/bin/env python3
"""AlphaFold model selection and confidence handling.

In a zip package downloaded from AlphaFold DB, each entry holds several models (``*_model_1.cif`` …
``*_model_5.cif``) and matching confidence JSON files (``*_summary_confidences_0.json`` …
``*_summary_confidences_4.json``). Each confidence file contains per-residue pLDDT /
PAE data for one model; model-level summary scores are in the ``summary_confidences`` array.

This module provides:

- :func:`select_best_model` — choose the best model by confidence ranking
- :func:`scan_directory` — scan a directory for (model file, confidence file) pairs
- :func:`summarize_confidence` — extract summary metrics such as pTM / ipTM / mean pLDDT

Usage:
    from alphafold_models import select_best_model
    best = select_best_model(zip_path)
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from typing import Any, Optional, Union

__all__ = [
    "select_best_model",
    "scan_directory",
    "summarize_confidence",
    "load_confidence_json",
]

_MODEL_RE = re.compile(r"_model_(\d+)", re.IGNORECASE)
_CONF_RE = re.compile(r"_summary_confidences_(\d+)", re.IGNORECASE)


def load_confidence_json(source) -> dict:
    """Read a confidence JSON (file path, path inside a zip, or an already parsed dict).

    Args:
        source: a ``Path``, a zip member name, or a parsed dict.

    Returns:
        The confidence dictionary; an empty dict if parsing fails.
    """
    if isinstance(source, dict):
        return source
    try:
        if isinstance(source, str) and "::" in source:
            zip_path, member = source.split("::", 1)
            with zipfile.ZipFile(zip_path) as zf:
                return json.loads(zf.read(member).decode("utf-8"))
        return json.loads(Path(source).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError):
        return {}


def summarize_confidence(confidence: dict) -> dict:
    """Extract model-level summary metrics from a confidence JSON.

    Supports both JSON layouts used by AlphaFold DB:

    - single-model layout: ``{"residue1": [...], "plddt": [...], "max_pae": ...,
      "ptm": 0.8, "iptm": 0.6}``
    - collection layout: ``{"summary_confidences": [ {...}, {...} ], "pae": [...]}``

    Returns:
        A dictionary with ``ptm`` / ``iptm`` / ``mean_plddt`` / ``max_pae`` / ``n_residues`` /
        ``high_confidence_fraction``; missing items are None.
    """
    if not confidence:
        return {
            "ptm": None,
            "iptm": None,
            "mean_plddt": None,
            "max_pae": None,
            "n_residues": 0,
            "high_confidence_fraction": None,
        }

    plddt = confidence.get("plddt") or confidence.get("confidence") or []
    if not isinstance(plddt, list):
        plddt = []

    mean_plddt = sum(plddt) / len(plddt) if plddt else None
    high_fraction = (
        sum(1 for v in plddt if v >= 70) / len(plddt) if plddt else None
    )

    return {
        "ptm": confidence.get("ptm"),
        "iptm": confidence.get("iptm"),
        "mean_plddt": mean_plddt,
        "max_pae": confidence.get("max_pae"),
        "n_residues": len(plddt),
        "high_confidence_fraction": high_fraction,
    }


def _score_of(confidence: dict) -> float:
    """Model ranking score.

    Uses ``ptm`` first; if missing, falls back to mean pLDDT / 100;
    if that is missing too, falls back to 0. For complexes ``ptm + iptm`` could be weighted;
    here the conservative ``ptm + 0.5 * iptm`` is used (when both are present).
    """
    summary = summarize_confidence(confidence)
    ptm = summary.get("ptm")
    iptm = summary.get("iptm")
    if ptm is not None and iptm is not None:
        return float(ptm) + 0.5 * float(iptm)
    if ptm is not None:
        return float(ptm)
    mean_plddt = summary.get("mean_plddt")
    if mean_plddt is not None:
        return float(mean_plddt) / 100.0
    return 0.0


def select_best_model(
    zip_path: Union[str, Path],
    member_prefix: Optional[str] = None,
) -> Optional[dict]:
    """Choose the most confident model in an AlphaFold DB zip package.

    Args:
        zip_path: path to the zip file.
        member_prefix: only search under this prefix (usually the entry name, e.g. ``AF-P69905-F1``).

    Returns:
        A dictionary with ``model_member`` / ``confidence_member`` / ``model_index`` /
        ``score`` / ``confidence`` (raw JSON) / ``summary`` (summary metrics);
        None if no model is found.
    """
    zpath = Path(zip_path)
    if not zpath.exists():
        raise FileNotFoundError(f"zip not found: {zpath}")

    models: dict[int, str] = {}
    confidences: dict[int, str] = {}
    folders: dict[str, dict[str, Any]] = {}

    with zipfile.ZipFile(zpath) as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            folder = name.split("/", 1)[0]
            base = name.rsplit("/", 1)[-1]

            model_match = _MODEL_RE.search(base)
            conf_match = _CONF_RE.search(base)

            if base.endswith((".cif", ".pdb")) and model_match:
                index = int(model_match.group(1))
                models.setdefault(index, name)
                folders.setdefault(folder, {"models": {}, "confidences": {}})
                folders[folder]["models"][index] = name

            if base.endswith(".json") and conf_match:
                index = int(conf_match.group(1))
                confidences.setdefault(index, name)
                folders.setdefault(folder, {"models": {}, "confidences": {}})
                folders[folder]["confidences"][index] = name

        results: list[dict] = []
        for folder, content in folders.items():
            if member_prefix and folder != member_prefix:
                continue
            if not content["models"] or not content["confidences"]:
                continue

            best_index = None
            best_score = -1.0
            for index, member in sorted(content["confidences"].items()):
                try:
                    data = json.loads(zf.read(member).decode("utf-8"))
                except (ValueError, OSError):
                    continue
                score = _score_of(data)
                if score > best_score:
                    best_score = score
                    best_index = index

            if best_index is None:
                # Without a confidence file, fall back to the first model
                best_index = min(content["models"]) if content["models"] else None
                best_score = 0.0

            if best_index is None or best_index not in content["models"]:
                continue

            conf_member = content["confidences"].get(best_index)
            conf_data = (
                load_confidence_json(f"{zpath}::{conf_member}") if conf_member else {}
            )
            results.append(
                {
                    "folder": folder,
                    "model_member": content["models"][best_index],
                    "confidence_member": conf_member,
                    "model_index": best_index,
                    "score": best_score,
                    "confidence": conf_data,
                    "summary": summarize_confidence(conf_data),
                }
            )

    if not results:
        return None
    # With several entries, take the highest score
    return max(results, key=lambda r: r["score"])


def scan_directory(directory: Union[str, Path], pattern: str = "*.zip") -> list[dict]:
    """Scan all AlphaFold zip packages in a directory and choose the best model in each.

    Args:
        directory: directory path.
        pattern: glob pattern for zip files.

    Returns:
        One result dictionary per zip, with ``zip_path`` and the best-model information.
    """
    d = Path(directory)
    if not d.is_dir():
        raise FileNotFoundError(f"directory not found: {d}")

    out: list[dict] = []
    for zip_path in sorted(d.glob(pattern)):
        try:
            best = select_best_model(zip_path)
        except (FileNotFoundError, zipfile.BadZipFile):
            continue
        if best is None:
            continue
        out.append({"zip_path": str(zip_path), **best})
    return out


def _main(argv: Optional[list[str]] = None) -> int:
    """Command-line entry point: list the best model for each entry in a zip."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="alphafold_models", description="AlphaFold best-model selection (command-line self-check)"
    )
    parser.add_argument("input", help="AlphaFold zip file or directory containing zip files")
    args = parser.parse_args(argv)

    target = Path(args.input)
    if target.is_dir():
        results = scan_directory(target)
    else:
        best = select_best_model(target)
        results = [{"zip_path": str(target), **best}] if best else []

    if not results:
        logger.warning("No usable model found")
        return 1
    for item in results:
        summary = item["summary"]
        logger.info(
            "%s | model_%s | score=%.3f | pTM=%s ipTM=%s mean pLDDT=%s",
            item.get("folder", "?"),
            item.get("model_index"),
            item.get("score", 0.0),
            summary.get("ptm"),
            summary.get("iptm"),
            (
                round(summary["mean_plddt"], 2)
                if summary.get("mean_plddt") is not None
                else None
            ),
        )
    return 0


if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
    from bioagent_core import get_logger

    logger = get_logger("bioagent.protein-interactions")
    sys.exit(_main())
