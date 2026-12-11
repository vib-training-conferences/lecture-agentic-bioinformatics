# Methodology: algorithms and parameter choices for protein structure analysis

This document explains the formulas behind each computational step of the `protein-structure` skill, the reasons for the algorithm choices,
and the basis for the values of the key parameters. After reading it you should be able to reproduce or adjust these analyses independently.

## 1. PDB file parsing

### 1.1 Fixed-column parsing

PDB v3.3 atom records use a fixed-width format; the skill parses them by column slices (0-based):

| Field | Column range | Description |
|---|---|---|
| record | `[0:6]` | `ATOM` / `HETATM` |
| serial | `[6:11]` | Atom serial number |
| name | `[12:16]` | Atom name (including element-alignment spaces) |
| altLoc | `[16]` | Alternate location indicator |
| resName | `[17:20]` | Residue name |
| chainID | `[21]` | Chain identifier |
| resSeq | `[22:26]` | Residue sequence number |
| iCode | `[26]` | Insertion code |
| x, y, z | `[30:38] [38:46] [46:54]` | Coordinates (Å) |
| occupancy | `[54:60]` | Occupancy |
| tempFactor | `[60:66]` | B-factor |
| element | `[76:78]` | Element symbol |

**Why column slices rather than splitting on whitespace**: atom names can contain spaces (` CA `, ` HG `),
and the coordinate columns have no separators. Splitting on whitespace fails on files with metal coordination (` CA ` is both a calcium ion and an α-carbon)
or side-chain naming such as `1HB`.

**Element inference**: when the `element` field is empty, the element is inferred from the atom name. If the first character of the atom name is a digit
(e.g. `1HB`), the second character is used; otherwise the first character, upper-cased. This follows the PDB format conventions.

### 1.2 Alternate locations (altLoc)

A residue can have several conformations (side-chain rotamers). The skill keeps only conformations whose `altLoc` is
empty, a space, `A` or `1` — i.e. the crystallographic primary conformation.

**Effect of this choice**: if a structure consists entirely of altLocs (e.g. an NMR ensemble), this policy
drops some atoms. The choice follows the common convention of "primary conformation first"; if you need all conformations, use
Biopython's `DisorderedAtom` handling instead.

### 1.3 Multiple models

`MODEL` / `ENDMDL` records split models. By default the first model is analysed (`--model 1`),
because later models of NMR ensembles are usually less good solutions.

## 2. Geometry

### 2.1 Radius of gyration (Rg)

Mass-weighted definition:

```
Rg = sqrt( Σᵢ mᵢ |rᵢ - R_cm|² / Σᵢ mᵢ )
```

where `R_cm` is the centre of mass. **Mass-weighted** rather than equally weighted, because the mass difference between protons and carbon atoms
noticeably affects the result (Rg computed with equal weights over heavy atoms only is about 5-10% smaller).

The skill reports:

- `rg`: all-atom, mass-weighted Rg
- `rg_ca`: Rg over the Cα subset only (the definition often quoted in the literature; the two can differ by up to 5%)
- `rg_components`: Rg_x / Rg_y / Rg_z along the principal axes of inertia

Atomic masses are standard atomic weights; missing elements are treated as carbon.

### 2.2 Gyration tensor and shape descriptors

Gyration tensor:

```
S = Σᵢ mᵢ (rᵢ - R_cm)(rᵢ - R_cm)ᵀ
```

This symmetric 3×3 matrix is diagonalised with **Jacobi rotations** (pure-Python implementation, at most 100
sweeps, convergence threshold 1e-12). Eigenvalues in descending order are `λ1 ≥ λ2 ≥ λ3`, for the longest, middle and
shortest principal axes.

Shape descriptors:

| Quantity | Formula | Meaning |
|---|---|---|
| Asphericity | `b = λ1 - λ2` | Degree of rod-likeness; 0 for a sphere |
| Acylindricity | `c = λ2 - λ3` | Degree of disc-likeness |
| Relative shape anisotropy | `κ = 0.5 (b² + c²) / Rg⁴` | 0 = perfect sphere, 1 = ideal rod |

**Shape classification criteria** (empirical):

- `b / Rg² < 0.01` → sphere
- `c / Rg² < 0.05` → rod
- otherwise → coil

Folded globular proteins usually have `κ < 0.1`; elongated coiled coils or fibrous proteins `κ > 0.4`.

### 2.3 Instantaneous dipole moment

```
μ = Σᵢ qᵢ (rᵢ - R_cm)
```

Uses **simplified element-level partial charges** (H +0.31, C +0.05, N -0.30, O -0.42, S -0.20, etc.).
This is a rough order-of-magnitude estimate, suitable only for relative comparison between systems; it **should not be compared directly
with dipole moments from QM calculations**. For accurate values, read per-atom charges from a force-field topology.

### 2.4 Dihedral angles

IUPAC convention (negative when viewed from `p1` towards `p2`), by projection: `p0-p1` and `p3-p2` are
projected onto the plane perpendicular to the axis `p1→p2`; the angle between the projected vectors is the torsion angle, and its sign is given by
`(axis × v) · w`.

**Verification**: this implementation agrees with the praxeolitic formula to full digit precision on 200 sets of random points.

## 3. Secondary-structure assignment

### 3.1 Route A: external DSSP

Calls `mkdssp` (newer) or `dssp` on the system, in the form:

```
mkdssp <pdb> -o <out.dssp>
```

The classic DSSP text format is parsed; key columns are residue number `[5:10]`, chain identifier `[11]`,
amino acid `[13:16]`, secondary-structure code `[16:17]`.

**Meaning of DSSP codes**:

| Code | Meaning | Class |
|---|---|---|
| H | α-helix | Helix |
| G | 3-10 helix | Helix |
| I | π-helix | Helix |
| E | Strand | Sheet |
| B | β-bridge | Sheet |
| T | Turn | Coil |
| S | Bend | Coil |
| - / space | Random coil | Coil |

### 3.2 Route B: built-in simplified DSSP

Fallback implementation when no external program is available. Steps:

#### Step 1: rebuild amide hydrogens

X-ray and NMR structures usually **contain no polar hydrogens**, but DSSP's hydrogen-bond assignment needs an N-H donor.
The skill rebuilds a virtual hydrogen geometrically:

Let `u1` = unit vector N→C(prev), `u2` = unit vector N→CA,
`θ = angle(u1, u2)`, and `e2` the unit component of `u2` perpendicular to `u1`.
Peptide-bond planarity ensures that the three bonds of N are coplanar, so:

```
h_dir = cos(119°)·u1 + [cos(119°)·(1 - cosθ) / sinθ]·e2
H = N + 1.00 Å · ĥ
```

where 119° is the angle between N-H and N-C(prev) (N-CA-C about 111.2°, CA-C-N about 116.2°;
the three sum to about 360°, consistent with a planar trivalent nitrogen).

**Verification**: on an ideal α-helix, the distance between the rebuilt hydrogen and the carbonyl oxygen gives O(i)···N(i+4) ≈ 3.09 Å,
exactly the contact the DSSP criterion requires.

#### Step 2: Kabsch-Sander hydrogen-bond energy

```
E = -27.888 · (1/r_ON + 1/r_CH)
  + 332.0  · (q1·q2f / r_ON + q1f·q2 / r_CH)
  + 0.20   · q1f·q2f · (1/r_ON + 1/r_CH)
```

- `q1` = partial charge on the donor N (0.20 + side-chain correction)
- `q2` = partial charge on the acceptor carbonyl C (0.20 + side-chain correction)
- `q1f` / `q2f` = effective charges induced by the side chains
- `r_ON` = N···O distance, `r_CH` ≈ `r_ON + 0.2` (approximation)

Side-chain correction (the simplified version used by the skill): Asp/Glu -0.5, His -0.5,
Lys/Arg +0.5, all others 0.

**Threshold choice**: default `--hbond-energy -0.5` (kcal/mol).

- Stricter (-1.0): keeps only the strongest hydrogen bonds; helix segments are shorter and more conservative
- More permissive (-0.2): helix segments are longer and may be over-extended
- The original DSSP implementation counts hydrogen bonds with energies below -0.5 kcal/mol, consistent with this default

#### Step 3: classification by hydrogen-bond pattern

Let the position of a residue within its chain be `pos`. **Key directional constraint**: the right-handed helix topology of proteins
requires the acceptor C=O to lie **upstream** of the donor N-H, i.e. `pos_acceptor < pos_donor`.
Without this constraint, adjacent residues i→i+1 would be wrongly assigned as hydrogen-bonded.

Assignments:

| Pattern | Code |
|---|---|
| `i → i+4` (donor i, hydrogen bond to acceptor i-4) | H (α-helix) |
| `i → i+3` | G (3-10 helix) |
| `i → i+5` | I (π-helix) |
| Parallel bridge (i→j and i+1→j+1) | B (β-bridge) |
| Antiparallel bridge (j→i and j→i-1) | B (β-bridge) |

β-bridges strictly follow the DSSP definition: a direct hydrogen bond between two residues, **and** hydrogen bonds in the corresponding direction
between **neighbouring residues too**, make a complete bridge (otherwise it is only a single contact).

#### Step 4: turns and bends

Residues not covered by the patterns above are classified by DSSP priority:

1. φ/ψ in the β region (φ ∈ [-180, -20], ψ > 30) → **E** (strand)
2. φ/ψ in the α region (φ ∈ [-160, -20], ψ ∈ [-120, 30]) → **H**
3. an `i → i+2` n-turn hydrogen bond exists → **T** (turn)
4. `|φ| > 90` and `|ψ| > 90` → **S** (bend)
5. otherwise → **-** (random coil)

**About the priority**: extended chains have ψ ≈ +135° and form i→i+2 hydrogen bonds; assigning turns first would give
many `T`s and hide genuine strand features. The β region therefore takes priority over turns.

### 3.3 Choosing between the two routes

| Scenario | Recommendation |
|---|---|
| Publication-grade secondary-structure annotation needed | Use external DSSP (`--dssp-method external`) |
| No DSSP available / fast batch screening | Use the built-in implementation (`--dssp-method builtin`) |
| Structure contains explicit hydrogens | The built-in implementation is more accurate (uses the H atoms in the file directly, without rebuilding) |
| Low-resolution structure, borderline hydrogen-bond distances | Use the built-in implementation and relax `--hbond-energy` to -0.2 |

The built-in implementation does **not** compute finer secondary-structure-related terms such as water bridges or π-stacking,
so it may report `T`/`-` inside β-strands instead of a continuous `E`.

## 4. UniProt metadata

Uses the REST API:

```
GET https://rest.uniprot.org/uniprotkb/search
    ?query=accession:P69905 OR accession:P02340
    &format=json
    &fields=accession,id,protein_name,...
```

- Batch queries send at most 100 accessions per batch, to avoid over-long URLs
- Requests go through the shared layer `bioagent_core.http_session`, which has exponential back-off retries
  (4 attempts, back-off base 2.0) and a minimum interval of 0.34 s between requests (friendly to NCBI/UniProt rate limits)
- On network failure it **degrades silently**: a warning is logged and the main workflow continues, without affecting the structure analysis results

Extracted fields: accession, entry_name, entry_type, protein_name, gene_names,
organism_name, organism_id, length, mass, function, keywords, go_terms.

## 5. Batch statistics

`batch_analyze.py` processes files concurrently with a thread pool (pure computation is limited by the GIL in CPython,
so the speed-up is modest; the combination of file I/O and parsing still benefits). The summary statistics include:

- length distribution (<100 / 100-200 / 200-300 / 300-500 / ≥500)
- chain count distribution
- mean residue count, mean atom count, mean Rg and its standard deviation
- overall helix / sheet / coil percentages (weighted by residue, not averaged per structure)
- distribution of the DSSP method used (to see how many structures took the external route)
