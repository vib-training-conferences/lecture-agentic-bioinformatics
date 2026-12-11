# Common problems and troubleshooting

This document is organised as "symptom → cause → solution" and covers the problems most often met when using the
`pymol-structure-visualization` skill in practice.

---

## 1. Input and parsing

### Symptom 1.1: error "input file does not exist"

```
SkillError: input file does not exist: complex.pdb
```

**Cause**: a typo in the path, or the current working directory is not the one you think.

**Solution**:

```bash
# Check that the file is really there
ls -la complex.pdb

# An absolute path is safest
python .../analyze_contacts.py --input /abs/path/complex.pdb --output ./out
```

On Windows, note the two spellings `/c/Users/...` (Git Bash) and `C:\Users\...`;
Python accepts the latter.

---

### Symptom 1.2: error "chain Z not in structure"

```
SkillError: chain ['Z'] not in structure (available: ['A', 'B', 'L'])
```

**Cause**: the chain identifiers are not the assumed `A`/`B`.

**Solution**: the error message already lists the available chains; copy them directly. Common unexpected sources:

- docking results rename chains to `A`, `B`, `C` (receptor/ligand/water)
- chains after a `TER` record in the PDB file
- after mmCIF conversion, chain IDs become integers or get a prefix

**Note**: the legacy `reset pdb chain model.py` performed this kind of chain-ID rewriting;
the new skill does not rewrite chain IDs — handle this yourself before the analysis.

---

### Symptom 1.3: far fewer atoms than expected

**Cause**: for a multi-MODEL file only the **first MODEL** is read.

```
2026-10-26 21:07:58 | INFO | Structure summary: 3 chain(s) / 13 residue(s) / 112 atom(s)
```

The "atoms" count in the log is what was actually read. If your file is an NMR ensemble (dozens of MODELs)
or trajectory snapshots, the atom count will be far smaller than `number of MODELs × atoms per model`.

**Solution**: decide which MODEL you want to analyse. The skill always takes the first one —
if you need another MODEL, extract it on its own first:

```bash
# Use a tool such as pdb_selaltloc, or simply extract the first MODEL with awk
awk '/^ENDMDL/{exit} {print}' multi.pdb > model1.pdb
```

---

### Symptom 1.4: CIF files cannot be read

**Cause**: the skill only parses PDB format.

**Solution**: convert first.

```bash
# With PyMOL (no GUI needed, -cq option)
pymol -cq script.pml
```

or convert in Python with `gemmi` / `biotite`.

---

## 2. Unexpected results

### Symptom 2.1: zero contacts

**Check in this order**:

1. **Wrong chains** — first run without `--chains` over all chain pairs and see whether there are any contacts
2. **`--max-distance` too small** — try `--max-distance 6.0` (the default)
3. **The chains really have no contacts** — two unrelated proteins placed together simply have no contacts
4. **The file is empty or parsing failed** — check whether the "atoms" count in the log is 0

---

### Symptom 2.2: implausibly many contacts (hundreds or thousands)

**Cause**: most likely `--max-distance` is set too large.

**Rule of thumb**: a typical protein-protein interface has on the order of **5-30** hydrogen bonds.
If an interface reports 500 "hydrogen bonds", they are certainly not hydrogen bonds.

**Solution**: tighten to 4.0-4.5 Å and look again.

```bash
python .../analyze_contacts.py --input c.pdb --output out/ --max-distance 4.0
```

**Another cause**: `--include-ambiguous-donors` is switched on. This makes ASP/GLU
donors as well, inflating hydrogen-bond counts. Make sure this is intended.

---

### Symptom 2.3: many contacts with distances < 2.0 Å

**Cause**: the structure itself has steric clashes, or there is a problem with coordinate precision.

**Diagnosis**:

```bash
# Find the closest contacts
python .../analyze_contacts.py --input c.pdb --output out/ --json out/c.json
python -c "
import json
d = json.load(open('out/c.json', encoding='utf-8'))
for r in sorted(d['contacts'], key=lambda x: x['min_distance'])[:10]:
    print(f\"{r['label_a']:12s} {r['label_b']:12s} {r['min_distance']:.3f}\")
"
```

**Solution**:

- check the structure quality with the `protein-structure` skill
- consider re-docking with `protein-docking-hdock` to obtain a clash-free conformation
- if only a few atoms are affected, you can accept it for now, but state it in the report

---

### Symptom 2.4: clearly too few hydrogen bonds

**Check**:

1. **Old version with an incomplete acceptor table** — fixed. If you are using the legacy repository's scripts, migrate to this skill
2. **The structure has no hydrogen atoms** — the skill decides by residue chemistry and **does not need hydrogen coordinates**,
   so this is usually not the cause. But if you switched to the PLIP route, missing hydrogens make PLIP
   miss many contacts
3. **`--include-ambiguous-donors` is off** — by default ASP/GLU are not donors.
   If your system is on the acidic side (e.g. lysosomal proteins), you can try switching it on

---

### Symptom 2.5: salt-bridge count differs from expectations

**Cause**: HIS is not counted as a positive residue by default.

The legacy repository counted HIS as positive, which **inflated salt-bridge counts** (HIS is only about 4%
protonated at pH 7.4). If you need a system with HIS salt bridges:

```bash
python .../analyze_contacts.py --input c.pdb --output out/ --include-histidine
```

---

### Symptom 2.6: ligand contacts not recognised

**Symptom**: no `Ligand_contact` in `by_type`, or the ligand residue is not in the results at all.

**Check**:

1. **The ligand is HETATM and was excluded by `--exclude-hetero`** — check the command line
2. **The ligand is not in the two chains analysed** — `--chains` accepts exactly 2 chains;
   if the ligand is in a third chain, it must be included in the analysis
3. **The ligand is too far from the protein** — beyond `--max-distance`

**Design note**: ligand contacts are **not** reported as π-π or hydrophobic contacts.
We do not know where the ligand's aromatic rings are or whether it is charged; forcing amino-acid tables onto it gives meaningless conclusions.
For precise types use `protein-interactions` (PLIP).

---

### Symptom 2.7: the hotspot residue ranking differs between runs

**Cause**: the sort key includes distance, with residue number as tie-breaker. For the same structure,
the result should be stable.

**Check**: make sure `--max-distance` was not changed. Changing the cut-off radius changes the set of contacts,
so the hotspot ranking naturally changes.

---

## 3. Output problems

### Symptom 3.1: garbled characters when opening the CSV in Excel

**Cause**: the CSV is UTF-8 encoded, but Excel on Chinese-language Windows reads it as GBK by default.

**Current behaviour**: the skill writes CSVs as **UTF-8 with BOM** (`utf-8-sig`),
so Excel recognises them correctly on double-click. If characters are still garbled:

- import with Excel's "Data → From Text/CSV" and select UTF-8 manually
- or use `iconv -f utf-8 -t gbk contacts.csv > contacts_gbk.csv`

---

### Symptom 3.2: outputs do not appear in the expected directory

**Check**:

1. without `--output`, the default is `<input name>_contacts/` **next to the input file**
2. the log prints the full path of every output — reading the log is most reliable
3. on Windows, beware of drive anchoring: `Path("out") / "C:\\x.json"` writes to the drive root.
   The skill's outputs are all guaranteed to be inside the output directory, but keep this in mind if you change the path concatenation yourself

---

### Symptom 3.3: the Mermaid graph fails to render

**Cause**: a node ID contains illegal characters.

**Current behaviour**: the skill already replaces `:` in residue labels with `_` (`A:ARG10` → `A_ARG10`).
If you wrote Mermaid content yourself, check whether node IDs contain `-`, spaces or full-width punctuation.

---

### Symptom 3.4: the generated PyMOL script reports errors

**Check**:

1. the `cmd.load('complex.pdb', 'complex')` in the script is **commented out** —
   fill in the actual path and uncomment it
2. how to run: `pymol -r script.pml` (no GUI) or `run script.pml` in an open PyMOL session
3. if `cmd.select` cannot find residues, check that the chain identifiers match `ChainA`/`ChainB` in the CSV

---

## 4. Performance problems

### Symptom 4.1: slow on large complexes

**Cause**: grid partitioning already removes the O(N²) cost; the remaining time is mostly the distance calculations for candidate pairs.

**Suggestions**:

1. **tighten `--max-distance`** — the number of candidate pairs grows with the cube of the radius
2. **analyse only the chain pairs you care about** — `--chains A B` rather than all chain pairs
3. **exclude water and ions** — `--exclude-hetero` is very effective for crystal structures with many crystallographic waters

Order of magnitude: 5,000 atoms with a 6 Å threshold usually finishes in 1-3 seconds.

---

### Symptom 4.2: high memory use

**Cause**: the JSON results contain the full atom-pair details of every contact.

For an interface with 200 contacts the JSON is a few hundred KB, which is no problem.
But for a large structure with a very wide `--max-distance` it can reach several MB.

**Solution**: when you do not need atom-level details, look only at `contacts.csv` (summary information only).

---

## 5. Common misuse

### Misuse 1: treating the skill's hydrogen-bond count as a publication-grade result

**Correction**: the skill assigns hydrogen bonds by **residue chemistry**, without checking hydrogen positions or
the D-H···A angle. This is **the best approximation when hydrogen coordinates are missing**, not an exact criterion.

For publication-grade interaction analysis use `protein-interactions` (PLIP).

### Misuse 2: treating `--max-distance` as a type threshold

**Correction**: `--max-distance` is the cut-off radius of the **geometric detection**.
The criterion thresholds for hydrogen bonds and salt bridges (3.5 / 4.0 Å) are fixed and do not change with it.

Setting `--max-distance` to 3.0 does not "make the hydrogen-bond criterion 3.0";
it means hydrogen bonds at 3.0-3.5 Å are **never detected at all**.

### Misuse 3: expecting the same results as the legacy repository

**Correction**: the legacy classification tables contradicted each other, and the contact detection itself (residue-level Cartesian product)
was wrong. The legacy repository usually reported **too many** contacts, with an implausible type distribution.

Differences between the two are **expected** — they are exactly what this skill fixes.

### Misuse 4: importing pymol in scripts

**Correction**: the core analysis has no third-party dependencies. PyMOL should only appear in **outputs**.
If you want visualisation in your own scripts, generate a `.pml` file and execute it;
do not turn PyMOL into an import dependency.

---

## 6. How to ask for help

For problems not covered here, please provide in an issue:

- the full command line and the `--verbose` log
- **basic information** about the input PDB (number of chains, residues, atoms — copy from the log)
- the difference between expected and actual results
- the Python version
- for numerical disagreements, the first few lines of `contacts.csv`

**Do not** attach full PDB files of large structures — a minimal fragment that reproduces the problem is enough.
