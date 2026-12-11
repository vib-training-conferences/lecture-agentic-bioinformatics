# Troubleshooting: protein-interactions

## 1. Parsing problems

### 1.1 `0` interactions / record count is zero

**Symptom**: the JSON has `interactions: []`, but `report.xml` clearly has content.

**Causes and remedies**:

1. **Wrong file**. Besides `report.xml`, the PLIP output directory also has `report.html` and `report.txt`.
   Make sure you passed `report.xml`.
2. **Schema mismatch**. Open the file in a text editor and check the structure of the root tags:
   * attribute style → `<site chain="A" resnr="102" ...>`;
   * child-element style → `<site><salt_bridge><resnr>102</resnr>...`.
   The skill supports both; if neither matches, the file was truncated or rewritten in a custom way.
3. **The report is an "empty report"**. If the structure has no recognisable ligand (no HETATM, or a ligand residue name
   not in PLIP's common ligand library), PLIP returns normally but the report contains no pocket.

**Check**: paste the first few dozen lines of `report.xml` and count the `<pocket>` elements.

### 1.2 Residue number shown as `?` or odd node names

**Symptom**: nodes such as `1?` or `LIG?` appear in the Mermaid graph.

**Cause**: a ligand label (`LIG:1:CL1`) was parsed as a protein label (`chain:resname+resnr:atom`).

**Remedy**: the skill decides by "whether the middle field contains `+`"; the `is_ligand` field returned by
`parse_residue_label` should be `True`. If it is not, check whether `plip_parser.py` has been modified.

### 1.3 Implausible salt-bridge pairs such as ARG–ARG

**Symptom**: residues with charges of the same sign appear under `Salt Bridge`.

**Cause**: the PLIP report itself is correct, but a **protein–protein** report is being interpreted as a protein–ligand
report, or the receptor/ligand roles are mixed up.

**Remedy**: check the `receptor_residue` / `ligand_residue` fields of the records to confirm the roles;
in a protein–protein setting, protein residues on both sides are normal.

## 2. Problems running PLIP

### 2.1 `plip` executable not found

**Symptom**: an error saying `plip` is unavailable.

**Remedy**:

```bash
conda install -c conda-forge plip     # or pip install plip
```

or specify it explicitly with `--plip-executable /path/to/plip`.

### 2.2 PLIP times out or crashes

**Symptom**: exits on timeout (default 600 s).

**Remedy**:

* relax the limit with `--plip-timeout 1800` (the first run on a large complex is slow);
* make sure hydrogens have been added to the structure (PLIP becomes much slower, or fails to converge, when it has to add them itself);
* PLIP's memory use explodes on very large structures (> 10⁵ atoms); cut out the residues around the binding site first.

### 2.3 Clearly too few hydrogen bonds in the report

**Cause**: the structure lacks hydrogens. X-ray structures usually have no H atoms.

**Remedy**: add hydrogens with `pdb2pqr` or `reduce`:

```bash
pdb2pqr --ff=AMBER --with-ph=7.4 1crn.pdb 1crn_pH.pdb
```

## 3. Statistics problems

### 3.1 Every hotspot residue has only 1 interaction

**Symptom**: each residue takes part in only 1 interaction.

**Cause**: receptor / ligand roles swapped, or only the ligand side counted.

**Remedy**: the JSON gives `hot_residues.receptor` and `hot_residues.ligand` separately;
in a protein–ligand system, binding hotspots usually appear ≥ 3 times on the receptor side.

### 3.2 Fewer interactions in total than in the PLIP HTML report

**Cause**: the parser handles only the 8 known interaction tags. PLIP reports also contain
sub-types such as `hbond_lig` / `hbond_prot` / `halogen`; those not covered are skipped.

**Remedy**: check the `skipped_types` field of `summarize_interactions` (if present),
or add the new tags to `PLIP_INTERACTION_TYPES` in `plip_parser.py`.

## 4. AlphaFold

### 4.1 No `*_model_N.cif` found in the zip

**Symptom**: no model can be selected.

**Cause**: the package layout differs from what is expected (some versions put models in `*.cif` with differently named confidence JSON files).

**Remedy**:

```bash
unzip -l AF-P69905-F1-model_v4.zip
```

Check the actual file names, then adjust the matching patterns in `alphafold_models.py`.

### 4.2 Very low `mean_plddt` (< 70)

**Cause**: the model itself is of poor quality (disordered regions, misfolding), or the wrong model was selected.

**Remedy**: confirm with the `pTM + 0.5·ipTM` ranking that the best model was selected;
if all models have low pLDDT, the target is not suitable for AlphaFold modelling; do not use it for interaction analysis.

### 4.3 Very low ipTM but high pTM

**Cause**: the single-chain fold is reliable, the multi-chain interface is not.

**Remedy**: do not draw conclusions from this model's interface interactions; use only intra-monomer data.

## 5. Visualisation problems

### 5.1 Mermaid graph does not render / reports an error

**Symptom**: the graph does not appear in the Markdown preview.

**Cause**: a node id or label contains illegal characters (`:`, `+`, `(`).

**Remedy**: node ids are already normalised (`L_A_ARG_102`). If you extend the parsing logic yourself,
make sure that "node ids use only letters, digits and underscores, and labels are quoted".

### 5.2 All edges have the same colour

**Symptom**: `linkStyle default` is in effect, giving a uniform colour.

**Remedy**: delete the `linkStyle default` line and use `linkStyle <index> stroke:<color>` for each edge instead.

### 5.3 PyMOL script reports a syntax error

**Symptom**: `syntax error` on some line.

**Cause**: when a residue number has an insertion code (e.g. `102A`), `resi 102A` must be written as `resi 102A`
(PyMOL supports this), but it fails if string concatenation produced an empty residue number.

**Remedy**: make sure the selection is not empty; check with `print count(sel)`.

## 6. Self-check list

```bash
# 1) Help works
python skills/protein-interactions/scripts/analyze_interactions.py --help

# 2) Parser self-check (built-in sample report)
python skills/protein-interactions/scripts/plip_parser.py

# 3) Full workflow + graph generation
python skills/protein-interactions/scripts/analyze_interactions.py \
    --input work/plip_test/report.xml --output work/out_inter \
    --make-mermaid --make-pymol

# 4) Specification check
python scripts/validate_skills.py
```
