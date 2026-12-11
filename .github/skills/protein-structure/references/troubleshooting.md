# Common problems and troubleshooting

This document collects the real failure modes of the `protein-structure` skill in the format "symptom → cause → remedy".

## 1. Parsing problems

### Symptom: `no atom records parsed`

**Cause**: the input file is not in PDB format, or uses a format with different column offsets.

**Diagnosis**:

```bash
head -5 your_file.pdb        # the first lines should contain ATOM/HETATM
awk 'substr($0,1,4)=="ATOM"' your_file.pdb | wc -l
```

If `ATOM` records exist but parsing still fails, check whether the file is in **mmCIF** format (`.cif` / `.pdbx`).
mmCIF uses the `ATOM` keyword but not PDB's fixed columns; the skill does not parse mmCIF.

**Remedy**: convert to PDB format first (`gemmi convert`, `pdb2pqr` or
`Bio.PDB.MMCIFParser` → `PDBIO`).

### Symptom: far fewer residues than expected

**Cause**: alternate-location filtering is too aggressive, or the file contains only `MODEL` records and no `ATOM`.

**Diagnosis**: count atoms per altLoc:

```bash
awk '/^ATOM/ {print substr($0,17,1)}' your_file.pdb | sort | uniq -c
```

**Remedy**: by default the skill keeps the primary conformation (altLoc empty/`A`/`1`). If the structure has only a `B` conformation,
change the altLoc filter after `_parse_atom_line` in `pdb_parser.py`.

### Symptom: chains split into several pieces, or confused chain IDs

**Cause**: the file uses `TER` records to separate segments but reuses the same chainID, or uses `segid` instead of `chainID`.

**Diagnosis**:

```bash
grep -c "^TER" your_file.pdb
awk '/^ATOM/ {print substr($0,22,1)}' your_file.pdb | sort -u
```

**Remedy**: the skill identifies residues uniquely by `(chain_id, res_seq, icode)`, so repeated residue numbers under the same chainID
are merged. With `TER`-separated segments that reuse a chainID, clean the file first with tools such as
`pdb_selaltloc` / `pdb_split`.

### Symptom: atoms missing from the element counts / wrong element identification

**Cause**: the `element` column (76-78) is empty and inference from the atom name failed.

**Remedy**: the skill's inference rule (use the second character if the first is a digit) covers the vast majority of cases.
For special names (e.g. `HG` meaning mercury in metal coordination), check with `awk`:

```bash
awk '/^HETATM/ {print substr($0,77,2)}' your_file.pdb | sort -u
```

### Symptom: `X` in the sequence

**Cause**: non-standard residues (HETATM modified residues, MSI, SEC, etc.).

**Remedy**: this is expected behaviour. The skill maps MSE to M and other non-standard residues to X.
For the complete sequence, output the `HETATM` modified residues.

## 2. Secondary-structure problems

### Symptom: the built-in DSSP reports 0% helix, but the structure is clearly helical

**Causes** (most likely first):

1. **The structure lacks hydrogens and rebuilding failed** — if a residue lacks `N` or `CA`, the hydrogen cannot be rebuilt.
2. **The chain is broken by `TER`** — the `pos` sequence is discontinuous at segment boundaries, misaligning the `i → i+4` assignment.
3. **Coordinates are in nm, not Å** — Cα-Cα distances become 0.38 Å and all hydrogen-bond distance criteria fail.
4. **Threshold too strict** — `--hbond-energy -0.5` is too strict for some low-resolution structures.

**Diagnosis**:

```bash
# Check Cα-Cα distances (should be ~3.8 Å)
python - <<'EOF'
import sys; sys.path.insert(0, "skills/protein-structure/scripts")
from pdb_parser import parse_pdb_file
import math
s = parse_pdb_file("your_file.pdb")
for chain in s.model.chains:
    ca = [r.get("CA") for r in chain if r.get("CA")]
    ds = [math.dist(a.coord, b.coord) for a, b in zip(ca, ca[1:])]
    print(chain.chain_id, "CA-CA mean", round(sum(ds)/len(ds), 2) if ds else "N/A")
EOF
```

A mean around 0.38 means the units are nm (OpenMM writes nm by default).

**Remedy**:

- units are nm → multiply everything by 10 to get Å
- threshold too strict → `--hbond-energy -0.2`
- chain broken → check the `TER` records

### Symptom: the built-in DSSP assigns β-strands as `T` (turn) or `-`

**Cause**: assignment inside strands relies on φ/ψ in the β region. If φ/ψ are off, or low-resolution refinement
has distorted the dihedrals, residues fall into the turn/coil branches.

**Diagnosis**: look at the `phi` / `psi` fields in the output. An ideal β-strand has φ ≈ -139°, ψ ≈ +135°.

**Remedy**: use external DSSP (`--dssp-method external`) for authoritative results.

### Symptom: external DSSP and the built-in implementation differ a lot

**Common causes**:

1. External DSSP uses a different energy model and a more complete hydrogen-bond network calculation (including water bridges)
2. External DSSP uses explicit hydrogens in the file (if any), whereas the built-in implementation rebuilds virtual hydrogens
3. The built-in implementation simplifies β-bridges to require two adjacent hydrogen bonds; DSSP also counts isolated contacts as bridges

**Is it acceptable?** On the same structure the **overall secondary-structure distributions** (helix + sheet + coil) of the two
should usually differ by no more than 5-10%. More than 20% means the structure is abnormal or the threshold needs adjusting.

### Symptom: `mkdssp` not found

**Cause**: not installed, or not on PATH.

**Diagnosis**:

```bash
which mkdssp || which dssp
mkdssp --version
```

**Remedy**:

```bash
conda install -c bioconda dssp
# or give the path
python scripts/analyze_structure.py --input x.pdb --output out/ \
    --dssp-method external --dssp-executable /opt/conda/bin/mkdssp
```

Note that newer `mkdssp` takes positional arguments + `-o`; older `dssp` uses `-o` for the output file.
The skill tries both command forms.

### Symptom: external DSSP times out

**Cause**: large structure (>5000 residues) + slow storage.

**Remedy**: as the timeout is not configurable, split the work into single structures, or use the built-in implementation directly
(pure Python, but without subprocess start-up overhead, so faster for small structures).

## 3. Geometry problems

### Symptom: Rg does not match literature values

**Checklist**:

1. **Different definitions**: all-atom Rg vs Cα-only Rg can differ by 5-10%. The output gives both `rg` and
   `rg_ca`; check which one you are quoting.
2. **Hydrogen handling**: an all-atom structure including H has a slightly larger Rg than one with heavy atoms only.
3. **Alignment**: Rg is **invariant to translation and rotation**, but only when counting the same set of atoms
   of the same structure. Mixing different models or different selections (`protein` vs `name CA`)
   gives meaningless results.
4. **Mass-weighted vs equally weighted**: the skill is mass-weighted.

### Symptom: `shape_class` is always `sphere` or always `coil`

**Cause**: the criterion thresholds (`b/Rg² < 0.01`, `c/Rg² < 0.05`) are on the conservative side.

**Remedy**: look at the raw descriptors `asphericity`, `acylindricity`,
`relative_shape_anisotropy` (κ). κ > 0.4 is already clearly anisotropic;
even if the class is `coil`, the shape is not spherical.

### Symptom: the dipole moment is clearly too large

**Cause**: the simplified element-level charges for metal ions (Zn²⁺ 1.30, Fe 1.80, etc.)
and anionic residues (Asp/Glu -0.42) accumulate into large contributions.

**Remedy**: the value is only for relative comparison **between conformations of the same system**.
For absolute values, use a force-field topology with charges.

## 4. UniProt query problems

### Symptom: message that `requests` is not installed and HTTP features are unavailable

**Remedy**: `pip install requests`. Note that without `--query-uniprot` there is **no network access at all**,
so the script does not fail because `requests` is missing.

### Symptom: all queries fail / 0 records returned

**Diagnosis**:

```bash
curl -s "https://rest.uniprot.org/uniprotkb/P69905.json?fields=accession" | head -c 200
```

- no network → check the proxy / firewall
- 404 returned → the file name is not a UniProt accession (a four-character PDB code such as `1CRN`
  is not an accession). Use a metadata source unrelated to `--dssp-method`,
  or provide the accession list by hand
- 429 returned (rate limited) → the shared layer already has retries and 0.34 s throttling; if it persists,
  reduce the batch size

### Symptom: some accessions return results, others do not

**Cause**: in UniProt these entries may be secondary entries (redundant TrEMBL entries have been merged),
unannotated, or deleted.

**Remedy**: returning fewer results than submitted is normal. The log reports how many were actually returned.

## 5. Output and batch problems

### Symptom: batch processing reports "no structure was analysed successfully"

**Diagnosis**: test the files one by one to find the common cause of failure:

```bash
for f in dir/*.pdb; do
  python scripts/analyze_structure.py --input "$f" --output /tmp/out -v 2>&1 | tail -2
done
```

### Symptom: output written to an unexpected location

**Cause**: without `--output`, the default is `output_dir` from `bioagent_core.get_config()`,
whose root comes from the `BIOPIPE_PROJECT_ROOT` environment variable or the current working directory.

**Remedy**: pass `--output` explicitly, or set the environment variable:

```bash
export BIOPIPE_PROJECT_ROOT=/path/to/project
```

### Symptom: batch runs are slow

**Suggestions**:

1. reduce `--max-files` and validate on a small set first
2. use `--dssp-method builtin` to avoid starting an external process per frame
3. increase `--workers` (the thread pool gives limited speed-up for pure-Python computation, but helps when I/O-bound)

## 6. Self-check list

Before submitting results, confirm:

- [ ] `python scripts/analyze_structure.py --help` exits normally
- [ ] `CA(i)-CA(i+1)` distances in the target file are 3.6-4.0 Å
- [ ] `Cα(i)-CA(i+4)` is about 6.0-6.4 Å in α-helical structures
- [ ] `O(i)···N(i+4)` is about 2.9-3.1 Å in helical structures
- [ ] helix content of built-in and external DSSP (if both available) differs by < 15%
- [ ] the residue count roughly matches the PDB file header (`REMARK 3` or SEQRES)
- [ ] `n_atoms` in the output JSON matches `grep -c "^ATOM"` (larger accordingly if HETATM is included)
