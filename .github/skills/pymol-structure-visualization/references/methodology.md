# Methodology: criteria and algorithms for inter-chain residue contacts

This document explains the origin of every criterion in the `pymol-structure-visualization` skill, the reasons for every
algorithm choice, and the 6 defects fixed when porting from the legacy repository `pymol_show/`.

---

## 1. Why contact types cannot be guessed from distance

An intuitive approach is: "distance < 3.5 Å means a hydrogen bond". That approach is wrong, for three reasons:

**First, distance carries no chemical information.** The carbon atoms of two alanine residues can be 3.4 Å apart
and there is **no** hydrogen bond between them — carbon has neither a lone pair nor a dissociable hydrogen.
Conversely, for an ARG guanidinium nitrogen and an ASP carboxyl oxygen 2.9 Å apart,
the interaction type is determined entirely by the **chemical identity of the residues**, not by the distance.

**Second, the same residue pair can satisfy several types at once.** Between the ARG guanidinium and the ASP carboxyl
there is both a protonated N–H···O hydrogen bond and an electrostatic salt bridge. Reporting only one type loses information;
reporting only "the shortest one" swings randomly between hydrogen bond and salt bridge.

**Third, different types have different "effective distances".** A hydrophobic contact can still be meaningful at 4.5 Å,
but calling two carbonyl oxygens 4.5 Å apart a "hydrogen bond" is clearly wrong.

The skill's chain of decisions therefore has **three levels**:

```
atom level   →  residue level           →  distance level
(whose atoms)   (which chemical pairing)    (close enough?)
```

The implementation decides at residue level, because PDB files usually **have no hydrogen coordinates**,
so atom-level donor/acceptor + H-angle criteria (PLIP's approach) cannot be used.
The residue level is **the best approximation when hydrogen coordinates are missing**.

---

## 2. Origin of the distance thresholds

| Type | Threshold | Basis |
|------|------|------|
| Hydrogen bond | 3.5 Å | N···O hydrogen-bond distances are usually 2.6-3.2 Å; 3.5 Å is the upper limit of "still a hydrogen bond" |
| Salt bridge | 4.0 Å | Salt bridges are slightly longer than hydrogen bonds, because electrostatic interactions decay more slowly with distance |
| Hydrophobic contact | 4.5 Å | The practical range of van der Waals contacts |
| π-π stacking | 5.0 Å | Aromatic ring centroid distances are usually 3.4-4.0 Å; 5.0 Å covers offset stacking |
| Cation-π | 6.0 Å | Cation-π has the longest effective distance |

**All of these thresholds are inherited from the legacy `interaction count.py`** — they are reasonable in themselves;
the problem was not the thresholds but that the old implementation did not combine the "chemical condition" and the "distance condition" correctly.

**Can the thresholds be adjusted?** `--max-distance` only controls the cut-off radius of the **geometric detection**;
it does not change each type's criterion threshold. If `--max-distance` is set to 3.0,
a hydrogen bond at 3.2 Å would still be **classified** as a hydrogen bond (since 3.2 < 3.5),
but it would never be detected — because the geometric detection filters by `--max-distance` first.

The correct usage is therefore: **`--max-distance` no smaller than 6.0** (the default), so that it acts only as a
"coarse filter"; use `--min-distance` for fine lower-limit filtering.

---

## 3. Choices in the chemistry tables

### 3.1 Donor table: why ASP/GLU are not in it

The legacy repository had two scripts, each with its own donor table, and they **contradicted each other**:

```python
# interaction count.py
donors = ["LYS", "ARG", "HIS", "SER", "THR", "TYR", "ASN", "GLN"]

# hbond count.py
donor_residues = ["LYS", "ARG", "HIS", "ASP", "GLU", "SER", "THR", "TYR"]
```

The latter also listed ASP/GLU as donors. Chemically this is wrong:

- the carboxyl group (–COOH) has pKa ≈ 4.1
- at physiological pH (7.4) the carboxyl group is **almost completely deprotonated** (> 99.9%)
- the deprotonated carboxylate has **no dissociable hydrogen**, so it is not a hydrogen-bond donor

Treating them as donors **systematically inflates hydrogen-bond counts** — and in the way most prone to inflation,
because ASP/GLU are extremely common on protein surfaces.

ASP/GLU are now outside `DONORS`; when needed, `--include-ambiguous-donors`
enables them explicitly (for special cases such as "in an environment at pH < 4").

### 3.2 Acceptor table: the old version missed SER/THR/HIS/TRP

```python
# interaction count.py
acceptors = ["ASP", "GLU", "ASN", "GLN", "TYR"]

# hbond count.py
acceptor_residues = ["ASP", "GLU", "TYR"]
```

Both tables missed SER (hydroxyl oxygen), THR (hydroxyl oxygen), HIS (imidazole nitrogen) and
TRP (indole nitrogen). These residues are very common on protein surfaces; missing them makes hydrogen-bond counts **too low**.

The skill unifies this as:

```
ACCEPTORS = {ASN, GLN, HIS, SER, THR, TYR, ASP, GLU}
```

Note that HIS is **both** donor **and** acceptor — the imidazole N can be protonated (donor)
or deprotonated (acceptor), which is exactly why it needs separate discussion.

### 3.3 Positive residues: why HIS is listed separately

```python
# old version
positive = ["LYS", "ARG", "HIS"]
```

The HIS imidazole has pKa ≈ 6.0. At physiological pH (7.4):

$$\text{protonated fraction} = \frac{1}{1 + 10^{(7.4 - 6.0)}} = \frac{1}{1 + 25.1} \approx 3.8\%$$

That is, only about **4%** of HIS is protonated. Counting all HIS as positive residues
**inflates salt bridges involving HIS about 25-fold**.

The skill's treatment:

```python
POSITIVE = frozenset({"LYS", "ARG"})        # almost fully protonated at physiological pH
POSITIVE_PARTIAL = frozenset({"HIS"})      # about 4% protonated
```

By default only `POSITIVE` counts; with `--include-histidine` HIS also takes part in salt-bridge and
cation-π assignment.

### 3.4 Hydrophobic table: the old version missed CYS

```python
# old version
hydrophobic = ["ALA", "VAL", "LEU", "ILE", "MET", "PHE", "TRP", "PRO"]
```

CYS was missing. The CYS thiol is somewhat polar, but in the protein core and in the hydrophobic core of binding interfaces
CYS plays a hydrophobic role. The skill adds it to `HYDROPHOBIC`.

### 3.5 Aromatic table

```python
AROMATIC = frozenset({"PHE", "TRP", "TYR", "HIS"})
```

The old version was `["PHE", "TYR", "TRP"]`, missing HIS. Although the imidazole is only a 5-membered ring,
it does have a π-electron system and can take part in π-π and cation-π interactions.

### 3.6 Ligands: why they are tagged separately instead of forced into the tables

Ligands (LIG, HEM, ADP …) are not standard amino acids; we **do not know**:

- where their aromatic rings are
- whether they are charged
- whether they are polar or non-polar

Forcing ligands into amino-acid tables gives meaningless conclusions —
e.g. treating a benzene-ring ligand as a "hydrophobic residue" (it is hydrophobic, but the conclusion is empty),
or a charged ligand as a "negative residue" (charge and protonation state are both unknown).

But ligand contacts **should not be silently dropped** either — the ligand binding site is often the very focus of a study.

So the skill does this:

```python
LIGAND_CONTACT = "Ligand_contact"
```

When either side is a non-standard residue, the contact is tagged `Ligand_contact` and the distance is reported as usual,
but residue-level classification is not applied. **For precise types use `protein-interactions` (PLIP)**,
which has complete ligand chemistry templates.

Water molecules are recognised separately (`residue_kind` returns `"water"`); water-water contacts are not reported.

---

## 4. Grid spatial partitioning

### 4.1 Why not brute-force pairwise comparison

A typical complex has 5,000-20,000 atoms. Brute-force pairwise comparison means:

$$\frac{20000 \times 19999}{2} \approx 2 \times 10^8 \text{ distance calculations}$$

A single distance calculation in pure Python takes about 1-2 µs, i.e. **200-400 seconds**. That is
completely unacceptable for batch processing.

### 4.2 Algorithm

1. Put atoms into cubic buckets with `cell_size = max_distance × 1.0001`
   - bucket index `floor(x / cell_size)`
2. Visit the **3×3×3 neighbourhood** of each bucket (27 buckets)
3. Compute the true Euclidean distance for candidate atom pairs, keeping those within the threshold
4. Merge atom-level contacts into residue pairs, recording the minimum distance

Complexity drops from O(N²) to nearly O(N) — in practice depending on spatial density, but on typical proteins
usually 50-200 times faster.

### 4.3 Why the cell size is multiplied by 1.0001

Buckets are **half-open** intervals `[k·s, (k+1)·s)`. If `s == max_distance`,
two atoms exactly `max_distance` apart may fall into buckets whose indices differ by **2**
(one at the right end of bucket k, one at the left end of bucket k+2), and scanning the 3×3×3 neighbourhood would miss them.

An early implementation scanned 5×5×5 (radius 2) to be safe. With `s = max_distance × 1.0001`:

- `s` is strictly greater than the maximum distance ⇒ bucket indices differ by at most 1 ⇒ scanning 3×3×3 is enough
- the 0.01% floating-point margin absorbs boundary jitter

The number of candidate pairs therefore drops about **4.6-fold** (125 → 27) with identical results —
verified pair by pair in `tests/test_pymol_structure_visualization.py::test_grid_matches_brute_force`.

### 4.4 Consistency guarantee

Grid partitioning is **pure optimisation** and must not change results. The test uses 60 deterministic pseudo-random atoms
and compares the grid results with brute-force pairwise results **residue pair by residue pair** (distances to 6 decimal places);
they must be identical.

---

## 5. Types are additive, not mutually exclusive

```python
def classify_pair_multi(res_a, res_b, distance, ...) -> list[str]:
```

Returns **all** matching types, sorted by priority:

```
hydrogen bond > salt bridge > π-π stacking > cation-π > hydrophobic contact
```

The priority reflects "specificity": a hydrogen bond is more specific than a hydrophobic contact, a salt bridge more specific than a general polar contact.

`classify_pair()` returns only the first matching type, for situations that need a single value.

**Why are π-π and cation-π handled separately?** Aromatic residues are also hydrophobic residues.
With mutually exclusive priority, PHE–PHE would be reported as a hydrophobic contact and the π-π information lost —
but π-π stacking is a **far more informative** conclusion than a hydrophobic contact. So these two types are reported independently,
whether or not the hydrophobic condition is also met.

---

## 6. The 6 defects fixed when porting from the legacy repository

### Defect 1: reporting "each came close" instead of "they touch each other" (the most fundamental)

Old implementation:

```python
cmd.select("tmp1", f"{sel1} within {cutoff} of {sel2}")   # selects residues
cmd.select("tmp2", f"{sel2} within {cutoff} of {sel1}")
# ...then the Cartesian product of the two residue sets
```

A `within` selector selects **residues that satisfy the condition**, not atom pairs. Taking the Cartesian product of the two residue sets
afterwards means: as long as some residue on side A has an atom within the cut-off,
and some residue on side B also has an atom within the cut-off, the pair is recorded as a contact —
**even if A's atom and B's atom are 10 Å apart**.

Example: an ARG side chain is long (reaching beyond 6 Å), and so is an ASP side chain. The terminal atom of the ARG
may be close to a completely unrelated residue on chain B, while the terminal atom of the ASP is close to another
residue on chain A. The old implementation would record (ARG, ASP) as a hydrogen bond, even though their actual contact atoms
might be 15 Å apart.

**How the skill fixes it**: distances are computed at **atom level** throughout; only atom pairs truly within the threshold
are recorded, and then merged into residue pairs.

### Defect 2: the PyMOL GUI had to be launched

Every legacy script started with `pymol.finish_launching(['pymol'])` and ended with `cmd.zoom()`.
Consequences: no runs at all on machines without PyMOL; no tests in CI; a GUI popped up on every run.

**How the skill fixes it**: all geometry is pure Python; PyMOL appears only in the **generated
`.pml` text**, as an output.

### Defect 3: hard-coded personal paths

```python
pdb_path = r"C:\Users\DELL\Desktop\1.pdb"
out_csv = r"C:\Users\DELL\Desktop\AC_interactions.csv"
root_dir = r"C:\Users\DELL\Desktop\output"
```

**How the skill fixes it**: everything goes through command-line arguments.

### Defect 4: contradictory classification tables

See section 3. **How the skill fixes it**: unified in a single `contact_chemistry` module.

### Defect 5: file names with spaces

Legacy script names such as `interaction count.py`, `hbond count.py`. They need quoting in the shell;
PyMOL's `run` command also handles paths with spaces poorly.

**How the skill fixes it**: all file names are valid Python module names
(`contact_chemistry.py` / `contact_geometry.py` / `analyze_contacts.py`).

### Defect 6: PLIP result aggregation relied on fixed paths + a pandas dependency

The legacy `use plip find interact region.py` walked the `interaction_residues.txt` files under `C:\Users\DELL\Desktop\output\*`
and aggregated them into Excel with pandas + openpyxl.

**How the skill fixes it**: PLIP report parsing is left to the existing `protein-interactions` skill
(avoiding a duplicate implementation); the skill's core analysis has no third-party dependencies.

---

## 7. Why the `protein-structure` parser is used

`analyze_contacts.py` first tries `import pdb_parser` (from the `protein-structure`
skill) and falls back to a built-in minimal parser if it is unavailable.

Benefits:

- **there is only one copy of the parsing logic**, so both skills necessarily interpret the same PDB file identically
- the `protein-structure` parser handles edge cases such as insertion codes, alternate locations, multiple MODELs
  and non-standard residues

The built-in fallback parser only slices columns and converts floats, as a degraded mode when the parser is unavailable.

---

## 8. Limitations of the method

An honest statement of the boundaries of this method:

1. **Residue level ≠ atom level**. A real hydrogen bond needs the hydrogen position and the D-H···A angle.
   Without hydrogen coordinates, the residue level is the best approximation, but not an exact criterion.
   **For publication grade use PLIP** (`protein-interactions`).

2. **Distance thresholds are general approximations**, not force-field parameters. In borderline cases of "does this contact really exist"
   (e.g. a hydrogen bond at 3.4 Å), different tools will disagree.

3. **Water-mediated contacts are not considered**. Two residues separated by 2 water molecules can still form an effective
   hydrogen-bond network. The skill looks only at direct contacts.

4. **Charge states assume pH 7.4**. Special environments (acidic lysosomes at pH 4.5,
   low-pH cavities inside proteins) require reconsidering the protonation state of ASP/GLU —
   which is exactly why `--include-ambiguous-donors` exists.

5. **No energy calculation**. The number and strength of contacts are not the same as binding affinity.

---

## 9. Self-check list

After running the analysis, check in order:

- [ ] the total number of contacts relates to `--max-distance` as expected (tightening the threshold should decrease it monotonically)
- [ ] the sum of the `by_type` items ≥ the number of typed contacts (since one contact can have several types)
- [ ] spot-check the atom pairs of 1-2 hydrogen bonds and re-check the distance with PyMOL `cmd.distance`
- [ ] confirm whether ligand contacts were recognised (`Ligand_contact` should appear if the structure has a ligand)
- [ ] the hotspot residue ranking is stable (the top 5 should hardly change when `--max-distance` changes)
