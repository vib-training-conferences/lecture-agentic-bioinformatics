# PyMOL structure visualisation and inter-chain contact analysis

Analyses inter-chain residue contacts from a PDB structure file, classifies them by chemistry (hydrogen bond / salt bridge / hydrophobic /
π-π stacking / cation-π), and writes CSV, JSON, a Mermaid interaction network graph and ready-to-run
PyMOL visualisation scripts.

**The core analysis has no third-party dependencies** — PyMOL is only an optional renderer; the scripts are outputs, not runtime dependencies.

## Quick start

```bash
export PYTHONPATH="$PWD/packages"

# Basic usage
python skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input complex.pdb --chains A B --output results/

# All chain pairs + Mermaid network graph + PyMOL scripts
python skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input complex.pdb --output results/ \
    --make-mermaid --make-pymol --make-pymol-contacts
```

## Scripts

| Script | Role |
|------|------|
| `scripts/analyze_contacts.py` | Main entry point: parsing → contact detection → classification → output |
| `scripts/contact_geometry.py` | Geometry engine: uniform grid spatial partitioning + residue-pair contact detection |
| `scripts/contact_chemistry.py` | Knowledge core: residue chemistry tables and contact type assignment |

## Contact types

| Type | Label | Criterion | Distance limit |
|------|------|------|----------|
| `Hydrogen_bond` | Hydrogen bond | Donor residue + acceptor residue | 3.5 Å |
| `Salt_bridge` | Salt bridge | Positive residue + negative residue | 4.0 Å |
| `Hydrophobic` | Hydrophobic contact | Hydrophobic residues on both sides | 4.5 Å |
| `Pi_Pi` | π-π stacking | Aromatic residues on both sides | 5.0 Å |
| `Cation_Pi` | Cation-π | Positive residue + aromatic residue | 6.0 Å |
| `Ligand_contact` | Ligand contact | Either side is a non-standard residue | Follows `--max-distance` |

A contact pair can have several types (e.g. ARG–ASP is both a hydrogen bond and a salt bridge).

For the full description see [SKILL.md](SKILL.md).

- Methodology: [references/methodology.md](references/methodology.md)
- Troubleshooting: [references/troubleshooting.md](references/troubleshooting.md)
