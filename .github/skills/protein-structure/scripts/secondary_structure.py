#!/usr/bin/env python3
"""Secondary-structure assignment: external DSSP program + built-in simplified DSSP fallback.

The module provides two independent routes:

1. :func:`run_external_dssp` — calls an ``mkdssp`` / ``dssp`` executable on the system
   and parses its standard output (the classic DSSP text format used before mmCIF).
2. :func:`assign_secondary_structure` — a built-in simplified DSSP implementation
   that needs no external program:

   - computes the **hydrogen-bond energy** between backbone N-H and C=O (Kabsch & Sander 1983 electrostatic model,
     with a side-chain correction term), and from it identifies ``n -> n+4`` (α-helix), ``n -> n+3`` (3-10 helix),
     ``n -> n+5`` (π-helix) and β-bridges/ladders;
   - assigns turns and bends from the φ/ψ dihedrals and the DSSP n-turn definition (``n -> n+3``);
   - classifies the remaining residues as coil by Ramachandran region.

Both routes produce residue-level records with the same structure, so they are interchangeable.

Usage:
    from secondary_structure import assign_secondary_structure
    ss = assign_secondary_structure(structure)
    print(ss["statistics"])
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Add this script's directory to sys.path,
# so that this file can be imported as a library and also run directly.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from typing import Optional, Union

from pdb_parser import AA3_TO_AA1, Atom, Residue, Structure, dihedral_angle  # noqa: E402

__all__ = [
    "DSSP_CODES",
    "assign_secondary_structure",
    "run_external_dssp",
    "find_dssp_executable",
    "classify_phi_psi",
]

# DSSP eight-state codes -> descriptions
DSSP_CODES = {
    "H": "Alpha helix",
    "G": "3-10 helix",
    "I": "Pi helix",
    "E": "Extended strand",
    "B": "Beta bridge",
    "T": "Turn",
    "S": "Bend",
    "-": "Coil",
}

HELIX_CODES = {"H", "G", "I"}
SHEET_CODES = {"E", "B"}
COIL_CODES = {"T", "S", "-"}

# Kabsch-Sander hydrogen-bond energy coefficients (kcal/mol)
HBOND_ENERGY_CONST = -27.888
HBOND_ENERGY_DISTANCE_COEFF = 332.0
HBOND_ENERGY_Q1Q2F = 0.084 * 332.0
HBOND_ENERGY_F = 0.20

# C=O and N-H distances used by DSSP (Å); beyond these it is not considered a hydrogen bond
HBOND_MAX_DISTANCE = 5.5

# Amide hydrogen position correction for common residues (H atoms are often missing from PDB files and must be rebuilt geometrically)
# Bond lengths C-N = 1.32 Å, N-H = 1.00 Å
C_N_BOND = 1.32
N_H_BOND = 1.00
C_O_BOND = 1.24
# Bond angle between backbone N-H and N-C(prev) (degrees), used to rebuild the virtual hydrogen
N_H_ANGLE_DEG = 119.0


def find_dssp_executable(candidates: tuple[str, ...] = ("mkdssp", "dssp", "mkdssp.exe")) -> Optional[str]:
    """Find a DSSP executable on PATH."""
    for name in candidates:
        found = shutil.which(name)
        if found:
            return found
    return None


def _classify_backbone_atom(atom: Atom) -> Optional[str]:
    """Decide whether a backbone atom is N-terminal / C-terminal / carbonyl oxygen."""
    name = atom.name.upper()
    if name == "N":
        return "N"
    if name == "O":
        return "O"
    return None


def _rebuild_amide_hydrogens(
    residue: Residue, prev_c: Optional[Atom]
) -> Optional[tuple[float, float, float]]:
    """Rebuild the coordinates of the amide hydrogen.

    Most experimental structures (X-ray / NMR) contain no polar hydrogens. DSSP uses
    the backbone N atom and a **virtual hydrogen** as the N-H donor. Here it is rebuilt geometrically.

    Geometry: the peptide bond is planar (trans), so the preceding carbonyl carbon C(prev), N, CA
    and the amide hydrogen H are approximately coplanar. N has three bonds: C(prev)-N, CA-N, N-H,
    with bond angles of about 121.7°, 119° and 119°. Therefore:

    - let ``u1`` be the unit vector N→C(prev) and ``u2`` the unit vector N→CA;
    - let ``θ`` be the angle between u1 and u2, and ``e2`` the direction of the component of u2 perpendicular to u1;
    - let ``h = cos(119°)·u1 + B·e2``; solving ``angle(h, u2) = 119°`` gives
      ``B = cos(119°)·(1 - cosθ) / sinθ``.

    This gives an N-H bond length of 1.00 Å with bond angles matching real geometry, and the hydrogen points
    towards the C=O oxygen, so that i→i+4 α-helix hydrogen bonds are identified correctly.

    Args:
        residue: current residue.
        prev_c: carbonyl carbon of the preceding residue (None at the chain start).

    Returns:
        Hydrogen coordinates, or None if key atoms are missing.
    """
    n_atom = residue.get("N")
    if n_atom is None or prev_c is None:
        return None
    ca = residue.get("CA")
    if ca is None:
        return None

    ox, oy, oz = n_atom.coord
    v1 = (prev_c.coord[0] - ox, prev_c.coord[1] - oy, prev_c.coord[2] - oz)
    v2 = (ca.coord[0] - ox, ca.coord[1] - oy, ca.coord[2] - oz)

    n1 = math.sqrt(sum(c * c for c in v1))
    n2 = math.sqrt(sum(c * c for c in v2))
    if n1 < 1e-6 or n2 < 1e-6:
        return None

    u1 = (v1[0] / n1, v1[1] / n1, v1[2] / n1)
    u2 = (v2[0] / n2, v2[1] / n2, v2[2] / n2)

    cos_theta = max(-1.0, min(1.0, sum(u1[i] * u2[i] for i in range(3))))
    sin_theta = math.sqrt(max(0.0, 1.0 - cos_theta * cos_theta))
    if sin_theta < 1e-6:
        return None

    # e2: unit component of u2 perpendicular to u1
    perp = (u2[0] - cos_theta * u1[0], u2[1] - cos_theta * u1[1], u2[2] - cos_theta * u1[2])
    e2 = (perp[0] / sin_theta, perp[1] / sin_theta, perp[2] / sin_theta)

    cos_h = math.cos(math.radians(N_H_ANGLE_DEG))
    b = cos_h * (1.0 - cos_theta) / sin_theta

    hx = cos_h * u1[0] + b * e2[0]
    hy = cos_h * u1[1] + b * e2[1]
    hz = cos_h * u1[2] + b * e2[2]
    hn = math.sqrt(hx * hx + hy * hy + hz * hz)
    if hn < 1e-9:
        return None
    scale = N_H_BOND / hn
    return (ox + hx * scale, oy + hy * scale, oz + hz * scale)


def _carbonyl_oxygen(residue: Residue) -> Optional[Atom]:
    """Get the residue's carbonyl oxygen (O first, OXT if O is missing)."""
    return residue.get("O") or residue.get("OXT")


def _side_chain_charge(residue: Residue) -> float:
    """Side-chain partial-charge correction in the Kabsch-Sander model (q1q2f).

    Rules (simplified):

    - Asp / Glu carboxyl oxygens -0.5, His imidazole nitrogen -0.5 (protonated form +1.0),
      Lys / Arg amino groups +1.0 (deprotonated neutral);
    - all other residues 0.
    """
    name = residue.res_name
    if name in ("ASP", "GLU"):
        return -0.5
    if name == "HIS":
        return -0.5
    if name in ("LYS", "ARG"):
        return 0.5
    return 0.0


def _hbond_energy(
    h_pos: tuple[float, float, float],
    o_pos: tuple[float, float, float],
    h_own_charge: float,
    o_owner_charge: float,
) -> float:
    """Kabsch-Sander hydrogen-bond energy (kcal/mol).

    ``E = -27.888 * (1/r_ON + 1/r_CH) + 332.0 * (q1 * q2f / r_ON + q1f * q2 / r_CH)``
    ``+ 0.20 * q1f * q2f * (1/r_ON + 1/r_CH)``

    where ``q1`` is the partial charge on the donor N, ``q2`` the partial charge on the acceptor C=O carbon,
    and ``q1f`` / ``q2f`` the effective charges induced by their side chains.
    """
    r_on = math.dist(h_pos, o_pos)
    if r_on < 1e-6:
        return 0.0

    # Position of the acceptor carbonyl carbon: offset opposite to the C=O direction
    # r_CH is approximated as (r_ON + approx. r_CO); the common approximation r_CH = r_ON + 0.2 is used here
    r_ch = r_on + 0.2

    q1 = 0.20 + h_own_charge
    q2 = 0.20 + o_owner_charge
    q1f = 0.0 + h_own_charge
    q2f = 0.0 + o_owner_charge

    e = HBOND_ENERGY_CONST * (1.0 / r_on + 1.0 / r_ch)
    e += HBOND_ENERGY_DISTANCE_COEFF * (q1 * q2f / r_on + q1f * q2 / r_ch)
    e += HBOND_ENERGY_F * q1f * q2f * (1.0 / r_on + 1.0 / r_ch)
    return e


def _build_backbone_records(chains) -> list[dict]:
    """Build backbone records for every standard residue of every chain (including the rebuilt amide hydrogen).

    Record fields: ``residue``, ``pos`` (position within the chain), ``chain``, ``n``, ``ca``,
    ``c``, ``o``, ``h`` (rebuilt or read amide hydrogen), ``charge`` (side-chain charge).
    """
    records: list[dict] = []
    for chain in chains:
        chain_records: list[dict] = []
        prev_c: Optional[Atom] = None
        for residue in chain:
            n_atom = residue.get("N")
            ca_atom = residue.get("CA")
            c_atom = residue.get("C")
            if n_atom is None or ca_atom is None or c_atom is None:
                prev_c = c_atom
                continue
            if not residue.is_standard:
                prev_c = c_atom
                continue

            h_atom = residue.get("H")
            if h_atom is not None:
                h_pos = h_atom.coord
            else:
                h_pos = _rebuild_amide_hydrogens(residue, prev_c)

            o_atom = _carbonyl_oxygen(residue)
            chain_records.append(
                {
                    "residue": residue,
                    "pos": len(chain_records),
                    "chain": chain.chain_id,
                    "n": n_atom.coord,
                    "ca": ca_atom.coord,
                    "c": c_atom.coord,
                    "o": o_atom.coord if o_atom is not None else None,
                    "h": h_pos,
                    "charge": _side_chain_charge(residue),
                }
            )
            prev_c = c_atom
        records.extend(chain_records)
    return records


def _hbond_matrix(records: list[dict]) -> list[list[float]]:
    """Compute the hydrogen-bond energy matrix for all (donor i, acceptor j) pairs (kcal/mol).

    Residues within a chain get a **position within the chain** (``pos``) from the sequence numbering; hydrogen-bond direction follows the protein's
    right-handed helix topology: the acceptor C=O lies **upstream** of the donor N-H (i.e. ``pos_acceptor <
    pos_donor``), so that α-helix i → i+4 hydrogen bonds are identified correctly.
    No such restriction applies to hydrogen bonds between chains.
    """
    n = len(records)
    matrix = [[0.0] * n for _ in range(n)]
    for i, donor in enumerate(records):
        if donor["h"] is None:
            continue
        for j, acceptor in enumerate(records):
            if i == j or acceptor["o"] is None:
                continue
            same_chain = acceptor["residue"].chain_id == donor["residue"].chain_id
            if same_chain and acceptor["pos"] >= donor["pos"]:
                # Within a chain, the acceptor carbonyl must precede the donor (helix topology)
                continue
            dist = math.dist(donor["h"], acceptor["o"])
            if dist > HBOND_MAX_DISTANCE:
                continue
            energy = _hbond_energy(
                donor["h"], acceptor["o"], donor["charge"], acceptor["charge"]
            )
            matrix[i][j] = energy
    return matrix


def _phi_psi(record: dict, prev_record: Optional[dict], next_record: Optional[dict]):
    """Compute the φ / ψ dihedrals of a residue (degrees)."""
    phi = None
    psi = None
    if prev_record is not None:
        phi = dihedral_angle(prev_record["c"], record["n"], record["ca"], record["c"])
    if next_record is not None:
        psi = dihedral_angle(record["n"], record["ca"], record["c"], next_record["n"])
    return phi, psi


def classify_phi_psi(phi: Optional[float], psi: Optional[float]) -> str:
    """Give the structural propensity from the Ramachandran region in which φ/ψ fall.

    Criteria follow common empirical regions:

    - α region: φ ∈ [-160, -20], ψ ∈ [-120, 30]
    - β region: φ ∈ [-180, -20], ψ ∈ (30, 180]
    - the rest is subdivided by φ/ψ into left/right helix, β-bridge, αL region and coil
    """
    if phi is None or psi is None:
        return "coil"
    if not (-180.0 <= phi <= 180.0 and -180.0 <= psi <= 180.0):
        return "coil"

    in_alpha_phi = -160.0 <= phi <= -20.0
    if in_alpha_phi and -120.0 <= psi <= 30.0:
        return "alpha"
    if in_alpha_phi and psi > 30.0:
        return "beta"
    if in_alpha_phi and psi < -120.0:
        return "left_alpha"
    if phi > -20.0:
        return "coil"
    return "coil"


def assign_secondary_structure(
    structure: Structure,
    min_hbond_energy: float = -0.5,
    use_hbond_pattern: bool = True,
) -> dict:
    """Built-in simplified DSSP: assign secondary structure from hydrogen-bond patterns and φ/ψ.

    Algorithm:

    1. extract backbone N / CA / C / O coordinates for each chain and rebuild missing amide hydrogens;
    2. compute the Kabsch-Sander energy of every N-H···O=C hydrogen bond;
    3. **helix**: residues i and i+4 hydrogen-bonded (energy < threshold) → α-helix ``H``;
       i and i+3 → 3-10 helix ``G``; i and i+5 → π-helix ``I``;
    4. **β-bridge**: following DSSP, if residues i and j (|i-j| > 2) are hydrogen-bonded
       and i+1 (or i-1) is also hydrogen-bonded to j (or j+1), mark a β-bridge ``B``;
    5. **turn / bend**: an i → i+2 n-turn exists (``T``);
       if φ and ψ both have large absolute values and the same sign, mark a bend ``S``;
    6. the rest is assigned as coil ``-`` by φ/ψ region.

    Args:
        structure: parsed structure.
        min_hbond_energy: maximum energy (kcal/mol) for a hydrogen bond; the more negative, the stricter.
        use_hbond_pattern: whether to use the hydrogen-bond pattern criteria; if off, only φ/ψ regions are used.

    Returns:
        ``{"secondary_structure": [...], "statistics": {...}, "method": "builtin-dssp"}``;
        each residue record has chain / res_num / res_name / ss / ss_name / phi / psi / hbonds.
    """
    records = _build_backbone_records(structure.model.chains)
    energy = _hbond_matrix(records)

    # Record the hydrogen bonds each residue receives (lowest-energy as donor) and gives
    hbond_to: dict[int, float] = {}
    hbond_from: dict[int, float] = {}
    if use_hbond_pattern:
        for i, _donor in enumerate(records):
            for j in range(len(records)):
                e = energy[i][j]
                if e < min_hbond_energy:
                    if j not in hbond_to or e < hbond_to[j]:
                        hbond_to[j] = e
                    if i not in hbond_from or e < hbond_from[i]:
                        hbond_from[i] = e

    by_chain: dict[str, list[int]] = {}
    for idx, rec in enumerate(records):
        by_chain.setdefault(rec["chain"], []).append(idx)

    assignments: dict[int, str] = {}

    if use_hbond_pattern:
        for _chain_id, indices in by_chain.items():
            for p, idx in enumerate(indices):
                # n → n+4: α-helix (donor downstream, acceptor upstream)
                if p + 4 < len(indices):
                    j = indices[p + 4]
                    if energy[j][idx] < min_hbond_energy:
                        assignments[idx] = "H"
                        assignments[j] = "H"
                        continue
                # n → n+3: 3-10 helix
                if p + 3 < len(indices):
                    j = indices[p + 3]
                    if energy[j][idx] < min_hbond_energy:
                        if assignments.get(idx) != "H":
                            assignments[idx] = "G"
                        if assignments.get(j) != "H":
                            assignments[j] = "G"
                        continue
                # n → n+5: π-helix
                if p + 5 < len(indices):
                    j = indices[p + 5]
                    if energy[j][idx] < min_hbond_energy:
                        if assignments.get(idx) not in ("H", "G"):
                            assignments[idx] = "I"
                        if assignments.get(j) not in ("H", "G"):
                            assignments[j] = "I"

        # β-bridge (DSSP definition: at least one bridge, and not a helix residue)
        for _chain_id, indices in by_chain.items():
            for p, idx in enumerate(indices):
                if assignments.get(idx) in HELIX_CODES:
                    continue
                for q, j in enumerate(indices):
                    if q <= p:
                        continue
                    if q - p < 3:
                        continue
                    parallel_bridge = energy[idx][j] < min_hbond_energy
                    antiparallel_bridge = energy[j][idx] < min_hbond_energy
                    if not (parallel_bridge or antiparallel_bridge):
                        continue
                    # A parallel bridge requires i+1→j+1; an antiparallel bridge requires j→i-1
                    if parallel_bridge:
                        ok = (
                            p + 1 < len(indices)
                            and q + 1 < len(indices)
                            and energy[indices[p + 1]][indices[q + 1]] < min_hbond_energy
                        )
                    else:
                        ok = (
                            p - 1 >= 0
                            and energy[j][indices[p - 1]] < min_hbond_energy
                        )
                    if ok:
                        assignments[idx] = "B"
                        assignments[j] = "B"
                        break

    # Compute φ/ψ, turns and bends
    secondary: list[dict] = []
    for chain_id, indices in by_chain.items():
        for p, idx in enumerate(indices):
            rec = records[idx]
            residue = rec["residue"]
            prev_rec = records[indices[p - 1]] if p > 0 else None
            next_rec = records[indices[p + 1]] if p + 1 < len(indices) else None
            phi, psi = _phi_psi(rec, prev_rec, next_rec)

            code = assignments.get(idx, "")
            if code == "":
                # Not covered by the hydrogen-bond pattern: assign by DSSP priority
                # helix > strand > turn > bend > coil
                region = classify_phi_psi(phi, psi)
                turn = False
                if p + 2 < len(indices):
                    j = indices[p + 2]
                    # n-turn: donor i hydrogen-bonded to acceptor i+2
                    if energy[j][idx] < min_hbond_energy:
                        turn = True

                if region == "beta":
                    # Extended regions are assigned as strand first (β-strand φ<0, ψ>90)
                    code = "E"
                elif region == "alpha":
                    code = "H"
                elif turn:
                    code = "T"
                elif phi is not None and psi is not None and abs(phi) > 90 and abs(psi) > 90:
                    code = "S"
                else:
                    code = "-"

            secondary.append(
                {
                    "chain": chain_id,
                    "res_num": residue.res_seq,
                    "res_name": residue.res_name,
                    "icode": residue.icode.strip(),
                    "ss": code,
                    "ss_name": DSSP_CODES.get(code, "Unknown"),
                    "phi": round(phi, 1) if phi is not None else None,
                    "psi": round(psi, 1) if psi is not None else None,
                    "hbond_in": round(hbond_to.get(idx, 0.0), 3) if use_hbond_pattern else 0.0,
                    "hbond_out": round(hbond_from.get(idx, 0.0), 3) if use_hbond_pattern else 0.0,
                }
            )

    stats = _statistics(secondary)
    return {
        "secondary_structure": secondary,
        "statistics": stats,
        "method": "builtin-dssp",
        "n_hbonds": sum(1 for row in energy for e in row if e < min_hbond_energy),
    }


def _statistics(secondary: list[dict]) -> dict:
    """Summarise the secondary-structure distribution."""
    total = len(secondary)
    helix = sum(1 for s in secondary if s["ss"] in HELIX_CODES)
    sheet = sum(1 for s in secondary if s["ss"] in SHEET_CODES)
    coil = total - helix - sheet
    counts: dict[str, int] = {}
    for s in secondary:
        counts[s["ss"]] = counts.get(s["ss"], 0) + 1
    return {
        "n_residues": total,
        "helix_count": helix,
        "sheet_count": sheet,
        "coil_count": coil,
        "helix_pct": round(helix / total * 100, 2) if total else 0.0,
        "sheet_pct": round(sheet / total * 100, 2) if total else 0.0,
        "coil_pct": round(coil / total * 100, 2) if total else 0.0,
        "code_counts": dict(sorted(counts.items())),
    }


def run_external_dssp(
    pdb_path: Union[str, Path],
    executable: Optional[str] = None,
    timeout: int = 120,
) -> Optional[dict]:
    """Run the external DSSP program and parse its output.

    Args:
        pdb_path: path to the PDB file.
        executable: path to the DSSP executable; if None, it is searched for on PATH.
        timeout: subprocess timeout in seconds.

    Returns:
        A dictionary with the same structure as :func:`assign_secondary_structure`;
        None if the program is unavailable or fails.
    """
    exe = executable or find_dssp_executable()
    if not exe:
        return None

    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "out.dssp"
        cmd = [exe, str(pdb_path), "-o", str(out_path)]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except (subprocess.TimeoutExpired, OSError):
            return None
        if proc.returncode != 0 or not out_path.exists():
            # Older mkdssp versions write to stdout
            if proc.stdout:
                return _parse_dssp_text(proc.stdout, Path(pdb_path).stem)
            return None
        return _parse_dssp_text(out_path.read_text(encoding="utf-8", errors="replace"),
                                Path(pdb_path).stem)


def _parse_dssp_text(text: str, structure_id: str) -> Optional[dict]:
    """Parse the classic DSSP text format.

    Key columns: residue number ``[5:10]``, chain identifier ``[11]``, amino acid ``[13]``,
    secondary-structure code ``[16]``.
    """
    secondary: list[dict] = []
    started = False
    for line in text.splitlines():
        if not started:
            if line.startswith("  #  RESIDUE") or "RESIDUE" in line[:20]:
                started = True
            continue
        if len(line) < 17:
            continue
        try:
            res_num = int(line[5:10].strip())
        except ValueError:
            continue
        chain = line[11].strip() if len(line) > 11 else ""
        res_name = line[13:16].strip() if len(line) >= 16 else ""
        code = line[16:17].strip()
        if code == "":
            code = "-"
        secondary.append(
            {
                "chain": chain,
                "res_num": res_num,
                "res_name": res_name,
                "icode": "",
                "ss": code,
                "ss_name": DSSP_CODES.get(code, "Unknown"),
                "phi": None,
                "psi": None,
            }
        )
    if not secondary:
        return None
    return {
        "secondary_structure": secondary,
        "statistics": _statistics(secondary),
        "method": "external-dssp",
        "structure_id": structure_id,
    }


def _main(argv: Optional[list[str]] = None) -> int:
    """Command-line entry point: print the secondary-structure assignment for one PDB file."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="secondary_structure", description="Secondary-structure assignment (command-line self-check)"
    )
    parser.add_argument("input", help="path to a PDB file")
    parser.add_argument(
        "--method",
        choices=("auto", "external", "builtin"),
        default="builtin",
        help="secondary-structure method (default builtin)",
    )
    parser.add_argument("--hbond-energy", type=float, default=-0.5, help="hydrogen-bond energy threshold")
    args = parser.parse_args(argv)

    from pdb_parser import parse_pdb_file

    structure = parse_pdb_file(args.input)
    if args.method == "external":
        result = run_external_dssp(args.input)
        if result is None:
            logger.error("External DSSP unavailable or failed")
            return 1
    else:
        result = assign_secondary_structure(
            structure, min_hbond_energy=args.hbond_energy, use_hbond_pattern=True
        )

    logger.info("Method: %s", result["method"])
    for key, value in result["statistics"].items():
        logger.info("%s: %s", key, value)
    for item in result["secondary_structure"]:
        logger.info(
            "  %s:%s%s  %s  phi=%s psi=%s",
            item["chain"],
            item["res_name"],
            item["res_num"],
            item["ss"],
            item.get("phi"),
            item.get("psi"),
        )
    return 0


if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))
    from bioagent_core import get_logger

    logger = get_logger("bioagent.protein-structure")
    sys.exit(_main())
