# Exercise 2 – Interface hotspots and the human checkpoint (25 min)

**Skill:** `pymol-structure-visualization`
**Data:** `data/pdb/1BRS.pdb`, barnase chain A with barstar chain D.
Offline fallback: `data/synthetic/two_chain_complex.pdb` (chains A and B).
**Learning goal:** the skill guide's checkpoint says to review the residue pairs for each
interaction type by hand. Do that, and see how a default parameter changes the biology.

## 1. Run the contact analysis (5 min)

> Use the pymol-structure-visualization skill on data/pdb/1BRS.pdb for chains A and D.
> Exclude waters and other HETATM records. Generate the Mermaid network and both PyMOL
> scripts. Output to results/ex02/default/.

Expected command (check that Copilot used the right chains):

```bash
python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input data/pdb/1BRS.pdb --chains A D --exclude-hetero \
    --make-mermaid --make-pymol --make-pymol-contacts --output results/ex02/default/
```

Before you go on: confirm in the PDB file (or on the RCSB entry page) that chains A and D
form one barnase–barstar pair in the asymmetric unit.

## 2. Rank the hotspots (5 min)

```bash
python -m src.interface_report hotspots results/ex02/default/contacts.csv \
    --top 15 --out results/ex02/default/hotspots.csv \
    --figure results/ex02/default/hotspots.png --title "1BRS A-D, default"
```

Open `contact_network.mmd` in the editor's Markdown preview to see the network.

## 3. Checkpoint: review the classification by hand (10 min)

Open `results/ex02/default/contacts.csv`. For each interaction type, look at the pairs:

- **Salt_bridge:** is every pair LYS/ARG against ASP/GLU? Distances 2.6–3.5 Å are typical.
- **Hydrogen_bond:** how many? A protein–protein interface usually has roughly 5–30
  (skill documentation). Hundreds would mean the cut-off is too large.
- **Untyped rows** (empty `Interaction_Type`): these are distance-only contacts. Are they
  noise, or is something missing from the classification table?
- Pick one salt bridge and check its distance yourself in a viewer (Mol\* on the RCSB
  page, or PyMOL locally with `draw_contacts.pml`).

## 4. One default, different biology (5 min)

By default the skill treats histidine as **neutral** (imidazole pKa ≈ 6). Mutagenesis showed
that barnase His102 matters for barstar binding, and that binding weakens as His102
deprotonates (Schreiber & Fersht 1993, *Biochemistry* 32:5145–5150,
doi:10.1021/bi00070a025). The same paper names Lys27, Arg59, Arg87 and His102 of barnase as
residues whose mutation to alanine weakens binding strongly.

Rerun with histidine counted as positive:

```bash
python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input data/pdb/1BRS.pdb --chains A D --exclude-hetero --include-histidine \
    --output results/ex02/his_positive/
python -m src.interface_report hotspots results/ex02/his_positive/contacts.csv --top 15
```

Discuss with your neighbour:

- Which of the four barnase residues above appear among your top hotspots, in each run?
- Which contacts changed type when histidine became positive?
- Which setting would you report in a paper, and how would you justify it in the methods?

Do not report a contact count without the parameters that produced it.
