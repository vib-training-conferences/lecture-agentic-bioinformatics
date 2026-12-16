"""Independent distance check for exercise 1 (Biopython, no skill code).

Usage:
    python exercises/ex01_distance_check.py data/pdb/1BRS.pdb A 83 D 39

Prints the shortest atom-atom distance between two residues and the atoms
involved. The skill reports the same quantity as ``Min_Distance`` in
``contacts.csv`` (rounded to 0.001 Å).
"""

import sys

from Bio.PDB import PDBParser


def residue(model, chain_id, number):
    """Return the standard residue (not water or ligand) with this number."""
    for res in model[chain_id]:
        if res.id[0] == " " and res.id[1] == number:
            return res
    raise SystemExit(f"No residue {number} in chain {chain_id}")


def main(argv):
    if len(argv) != 5:
        raise SystemExit(__doc__)
    pdb, chain_a, number_a, chain_b, number_b = argv
    model = PDBParser(QUIET=True).get_structure("x", pdb)[0]
    res_a = residue(model, chain_a, int(number_a))
    res_b = residue(model, chain_b, int(number_b))
    dist, atom_a, atom_b = min((a - b, a.get_id(), b.get_id())
                               for a in res_a for b in res_b)
    print(f"{chain_a}:{res_a.get_resname()}{number_a} {atom_a} -- "
          f"{chain_b}:{res_b.get_resname()}{number_b} {atom_b}: {dist:.3f} A")


if __name__ == "__main__":
    main(sys.argv[1:])
