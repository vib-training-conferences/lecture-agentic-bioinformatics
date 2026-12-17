# Data

## `synthetic/` – offline, committed, used by the tests

| File | Origin | Notes |
|---|---|---|
| `alpha_helix.pdb` | Upstream `examples/quickstart/inputs/` at the pinned commit | 8-residue ideal α-helix (φ = −57°, ψ = −47°). Hand-built geometry. |
| `two_chain_complex.pdb` | Same | Two short helices placed so the interface has one salt bridge and one π–π stack. Hand-built geometry. |
| `expected_quickstart.json` | Upstream `examples/quickstart/expected/expected.json` | Reference values for the two files above. Its `note` field is in Chinese, as upstream. |
| `synthetic_ligand_complex.pdb` | `scripts/make_synthetic_ligand.py` | `two_chain_complex.pdb` with chain B relabelled as HETATM `LIG`. Not a real complex. |
| `plip_synthetic_report.xml` | PLIP 3.0.1, `plip -f synthetic_ligand_complex.pdb -x` | Real PLIP output on synthetic input; used in exercise 4 and `tests/test_plip_parser.py`. |

None of these numbers describe a real protein. Do not present them as measurements.

## `pdb/` – real structures, fetched once by the instructor

Listed in `manifest.tsv`. Fetch, pin and commit before the lecture:

```bash
python scripts/fetch_pdb.py          # downloads to data/pdb/ and writes SHA256SUMS
git add data/pdb && git commit -m "Pin PDB entries for the lecture"
```

Participants then run `python scripts/fetch_pdb.py --verify` (no network).

| Entry | Why it is here | Check before teaching |
|---|---|---|
| 1BRS | Classic protein–protein interface with strong electrostatic complementarity. | The asymmetric unit holds three barnase–barstar complexes (barnase A, B, C; barstar D, E, F). Decide which pair to use (the exercises use A–D) and confirm the pairing in the structure. |
| 1HSG | Protein–ligand complex (indinavir, het code MK1) for PLIP. | The primary-citation title refers to HIV‑2 protease, while the entity is annotated as HIV‑1 protease (UniProt P03367). Look at the entry yourself and decide how to present it; this is a good "check the metadata" moment. |

Licence of PDB data: wwPDB files are available under CC0 1.0 (see https://www.wwpdb.org/about/usage-policies). Confirm the current policy if you redistribute.

## `plip/` – committed PLIP output for exercise 1 (fallback)

| File | Origin | Notes |
|---|---|---|
| `1BRS_AD/1BRS_report.xml`, `1BRS_report.txt` | PLIP 3.0.1, `plip -f data/pdb/1BRS.pdb -x -t -q -o <dir> --chains "[['A'],['D']]"` | Barnase (A) as receptor, barstar (D) as "ligand". 8 hydrogen bonds, 4 salt bridges, 6 hydrophobic, 1 π-stack, 16 water bridges. Use only if `plip` does not run. |

SHA-256 (`shasum -a 256 data/plip/1BRS_AD/*`):

```
f985e44655747f6b364f83b3783a832ebc245a386be8b35f78201bc99a9bec4f  1BRS_report.xml
597bb77e87a46dc11783c0eb313532313dcdd33a9fa5644eab295ff503c837bf  1BRS_report.txt
```

`plip/1BRS_AD/1BRS_salt_bridges_skill_format.xml`: hand-written teaching extract (4 salt bridges of the 1BRS A–D report, in the attribute layout the skill documents). Not PLIP output.
