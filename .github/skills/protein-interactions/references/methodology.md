# Methodology: PLIP report parsing and interaction analysis

## 1. Data sources and prerequisites

| Input | Description |
|---|---|
| PLIP `report.xml` | XML report in the PLIP output directory (`<job>/report.xml`) |
| AlphaFold `*.zip` | Download package from the AlphaFold Protein Structure Database, containing `*_model_N.cif` and `*_summary_confidences_N.json` |
| Structure file (PDB) | Used only with `--run-plip`; must be processed by PLIP first |

The input structure must **contain hydrogen atoms**. PLIP's criteria for hydrogen bonds, salt bridges and hydrophobic contacts all depend on hydrogen coordinates;
if the structure comes from an X-ray experiment and has no hydrogens added, PLIP skips many contacts and the output is markedly smaller.

## 2. The two PLIP XML schemas

### 2.1 Newer (attribute style, PLIP ≥ 2020)

```xml
<pocket name="pocket1" residues_count="12">
  <site chain="A" resnr="102" restype="ARG" onf="A:ARG+102:NE">
    <salt_bridge dist="2.9" onp="LIG:1:CL1" acc="A:ARG+102:NE" don="LIG:1:CL1"/>
  </site>
  <site chain="A" resnr="93" restype="TYR" onf="A:TYR+93:OH">
    <pi_stack dist="3.6" onp="LIG:1:CL1" group1="..." group2="..."/>
  </site>
</pocket>
```

* Residue identity is in the attributes of `<site>`: `chain` / `resnr` / `restype` / `onf`.
* Each interaction is a child element of `<site>`; the tag name is the interaction type (singular form).
* The participating atoms are given by `onp` (ligand side) and `acc` / `don` (receptor side).
* `dist` is the contact distance computed by PLIP (Å).

### 2.2 Older (child-element style)

```xml
<pocket name="pocket1">
  <site>
    <salt_bridge>
      <resnr>102</resnr>
      <restype>ARG</restype>
      <reschain>A</reschain>
      <restype_lig>LIG</restype_lig>
      <resnr_lig>1</resnr_lig>
      <dist>2.9</dist>
    </salt_bridge>
  </site>
</pocket>
```

* Residue fields are child elements; ligand-side fields have a `_lig` suffix.
* The parser supports both schemas: it first checks whether `<site>` has attributes and, if so, takes the newer branch;
  otherwise it reads the child elements and takes the older branch.

## 3. Residue label parsing

PLIP gives residue labels with atom names in `onf` / `onp`, in the format
`chain:resname+resnr:atom` (protein) or `resname:resnr:atom` (ligand / hetero atom).

They are distinguished by **whether the middle field contains `+`**:

| Label | Middle field | Interpretation |
|---|---|---|
| `A:ARG+102:NE` | `ARG+102` | Protein residue: chain=`A`, resname=`ARG`, resnr=`102` |
| `LIG:1:CL1` | `1` | Ligand atom: chain=`LIG`, resname=`LIG`, resnr=`1`, is_ligand=True |

If a ligand label were mistaken for a protein residue, the network node would show as `1?` (residue number missing) —
a parsing bug fixed in an early version of this skill; the `is_ligand` field now distinguishes them explicitly.

## 4. Interaction types and physical criteria

The skill extracts 8 types of PLIP interaction:

| Type | XML tag | Summary of PLIP criterion |
|---|---|---|
| Salt bridge | `salt_bridges` | Positively charged side chain (ARG/LYS/HIS) and negatively charged side chain (ASP/GLU) closer than 5 Å, with N/O atoms able to interact |
| Hydrophobic contact | `hydrophobic_interactions` | Side-chain carbons of two hydrophobic residues (ALA/VAL/LEU/ILE/PHE/MET/PRO/TRP/TYR, etc.) closer than 4.5 Å |
| Hydrogen bond | `hydrogen_bonds` | Donor D–H and acceptor A closer than 3.5 Å, with D–H···A angle > 120° |
| π-cation | `pi_cation_interactions` | Aromatic ring centroid and charged group closer than 6 Å, with the centroid-to-nearest-aromatic-atom distance within a reasonable range of the projection on the ring normal |
| π-stacking | `pi_stacks` | Two aromatic ring centroids closer than 5.5 Å, with ring planes at an angle < 30° (parallel) or > 150° (crossed T-shape) |
| Water bridge | `water_bridges` | Two water molecules each bonded to a donor/acceptor, with water–water distance < 3.5 Å |
| Halogen bond | `halogen_bonds` | X···acceptor distance < 3.5 Å and C–X···acceptor angle > 120° |
| Metal complex | `metal_complexes` | Metal ion and coordinating residue (ASP/GLU/HIS/CYS) closer than 3.0 Å |

The skill itself **does not recompute** these geometric criteria — it faithfully extracts the assignments PLIP has already made,
so results agree with PLIP's own; the criteria are listed above only for explanation and troubleshooting.

## 5. Summary statistics

For the set of extracted records it computes:

1. **Type counts** — number of occurrences of each interaction type.
2. **Receptor-side hotspot residues** — participation counts aggregated per residue, top N.
3. **Ligand-side hotspot residues** — likewise, labelled as ligand.
4. **Chain-level distribution** — interaction counts per chain, to identify the main binding interface.

Network nodes are residues (not atoms), so when one residue takes part in several interactions,
several edges point to the same node — which preserves the information that "one hotspot residue contacts several ligand atoms".

## 6. Mermaid network rendering

* Syntax: `flowchart LR`, split into two `subgraph` blocks for receptor / ligand.
* Node ids are normalised (`L_` + `chain_resname_resnr`) to avoid problems with Mermaid reserved words and special characters.
* Edge labels are human-readable interaction type names.
* Colouring: all edges are written first, then `linkStyle <index> stroke:<color>,stroke-width:1.5px;`
  sets the colour edge by edge by index. Mermaid's `linkStyle default` would give all edges the same colour
  and cannot express "colour by type", so each edge must be written individually.
* Each type has a fixed colour (`INTERACTION_COLORS`), so colours are consistent across runs.

## 7. PyMOL annotation script

The generated `.pml` contains:

* `select <name>, resi <resnr> and chain <chain>` — selects the residues taking part in interactions;
* `show sticks, <name>` / `color <type-color>, <name>` — shows them as sticks coloured by type;
* `label <name>, "<resname><resnr> (<type>)"` — labels residues with their interaction type;
* `distance ...` — draws distance measurements between the ligand and key receptor residues.

The script is a plain-text sequence of commands and can be run in batch with `pymol -r annotation.pml`.

## 8. AlphaFold model selection

AlphaFold DB download packages usually contain several models (recycled / BFE variants). Selection rule:

```
score = pTM + 0.5 × ipTM
```

`pTM` reflects confidence in the overall fold and `ipTM` confidence in multi-chain interfaces; for monomers the two are similar,
for complexes ipTM is decisive for whether the interface can be trusted. `pTM + 0.5·ipTM` is a common weighted compromise.

Confidence summary output: `ptm`, `iptm`, `mean_plddt`, `max_pae`,
`high_confidence_fraction` (fraction of residues with pLDDT > 90).

Interpreting pLDDT: > 90 high confidence (backbone position well defined); 70-90 acceptable (backbone roughly correct);
50-70 low (possibly misfolded); < 70 very high (essentially unusable).
[Translator's note: the last band is as written in the original; it presumably means < 50, very low.]

## 9. Parameter choice

| Scenario | Recommendation |
|---|---|
| Statistics only | `--format csv` |
| For reports / slides | `--make-mermaid` (Markdown renderers can embed it directly) |
| Structure visualisation needed | `--make-pymol`, then `run annotation.pml` in PyMOL |
| AlphaFold complexes | Check `iptm` first; ipTM < 0.6 means the interface prediction is unreliable |
| Large batches of reports | Pass a directory to `--input`; the script collects all `report.xml` files recursively |
