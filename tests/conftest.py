"""Shared paths and a helper to run the vendored skill scripts."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".github" / "skills"
SYNTHETIC = ROOT / "data" / "synthetic"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run_skill(script: Path, *args: str) -> subprocess.CompletedProcess:
    """Run a skill script exactly as a participant (or Copilot) would."""
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        p for p in (str(ROOT / "packages"), env.get("PYTHONPATH", "")) if p)
    return subprocess.run(
        [sys.executable, str(script), *args, "--quiet"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=True,
    )


@pytest.fixture(scope="session")
def contacts_dir(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("contacts")
    run_skill(SKILLS / "pymol-structure-visualization" / "scripts" / "analyze_contacts.py",
              "--input", str(SYNTHETIC / "two_chain_complex.pdb"), "--output", str(out),
              "--make-mermaid", "--make-pymol", "--make-pymol-contacts")
    return out


@pytest.fixture(scope="session")
def structure_dir(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("structure")
    run_skill(SKILLS / "protein-structure" / "scripts" / "analyze_structure.py",
              "--input", str(SYNTHETIC / "alpha_helix.pdb"), "--output", str(out),
              "--dssp-method", "builtin")
    return out
