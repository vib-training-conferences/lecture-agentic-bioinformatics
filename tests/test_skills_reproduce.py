"""The vendored skills must reproduce the upstream quickstart values.

Expected values: data/synthetic/expected_quickstart.json, copied unchanged from
upstream examples/quickstart/expected/expected.json at the pinned commit.
Inputs are synthetic, idealised geometry (see data/README.md).
"""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from conftest import ROOT, SYNTHETIC

EXPECTED = json.loads((SYNTHETIC / "expected_quickstart.json").read_text(encoding="utf-8"))
TOL = EXPECTED["float_tolerance"]


def _get(obj, dotted: str):
    """Resolve keys such as 'structures[0].chains[0].sequence'."""
    for part in dotted.split("."):
        if "[" in part:
            key, idx = part[:-1].split("[")
            obj = obj[key][int(idx)]
        else:
            obj = obj[part]
    return obj


def test_vendored_skills_match_lock():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "hash_tree.py"),
                             "--check", str(ROOT / "skills.lock.json")],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("key", sorted(EXPECTED["protein_structure"]))
def test_protein_structure_values(structure_dir, key):
    report = json.loads((structure_dir / "structure_analysis.json").read_text(encoding="utf-8"))
    expected = EXPECTED["protein_structure"][key]
    actual = _get(report, key)
    if isinstance(expected, float):
        assert actual == pytest.approx(expected, abs=TOL)
    else:
        assert actual == expected


def test_contact_counts(contacts_dir):
    report = json.loads((contacts_dir / "contacts.json").read_text(encoding="utf-8"))
    exp = EXPECTED["contacts"]
    assert report["summary"]["n_contacts"] == exp["summary.n_contacts"]
    assert report["summary"]["n_typed"] == exp["summary.n_typed"]
    assert report["summary"]["by_type"] == exp["summary.by_type"]


def test_contact_artefacts_written(contacts_dir):
    for name in ("contacts.csv", "contact_summary.csv", "contact_network.mmd",
                 "visualize_contacts.pml", "draw_contacts.pml"):
        assert (contacts_dir / name).stat().st_size > 0, name
