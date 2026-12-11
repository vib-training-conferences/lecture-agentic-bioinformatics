# Exercise 1 – Let the agent parse a structure, then check it (20 min)

**Skill:** `protein-structure`
**Data:** `data/pdb/1BRS.pdb` (barnase–barstar). Offline fallback: `data/synthetic/alpha_helix.pdb`.
**Learning goal:** delegate a routine analysis to an agent, then verify it with an
independent tool before you believe it.

## 1. Ask, do not type the command (5 min)

In Copilot Chat (Agent mode):

> Use the protein-structure skill to analyse data/pdb/1BRS.pdb with the built-in DSSP
> implementation. Write the results to results/ex01/. Show me the command you ran.

Copilot should run something close to:

```bash
python .github/skills/protein-structure/scripts/analyze_structure.py \
    --input data/pdb/1BRS.pdb --output results/ex01/ --dssp-method builtin
```

Note: the skill's log messages are in Chinese. Ask Copilot to translate them if needed.

## 2. Read the result yourself (5 min)

Open `results/ex01/structure_analysis.json` and write down:

| Quantity | Value | Where in the JSON |
|---|---|---|
| Number of chains | | `structure.n_chains` |
| Residues per chain | | `chains[*].n_residues` |
| Helix / sheet / coil (%) | | `ss_statistics` |
| Radius of gyration (Å) | | `geometry.radius_of_gyration.rg` |

Questions:

- The skill's own validation rule is *Rg ≈ 2.2 × N^0.38 Å* for a globular domain.
  Does that rule apply to this file? (What does the file contain: one domain, one complex,
  or more?)
- Barnase and barstar are both small proteins. Do the per-chain residue counts match what
  the manifest (`data/manifest.tsv`) and the PDB entry say?

## 3. Cross-check with a second parser (5 min)

```bash
python -m src.interface_report crosscheck data/pdb/1BRS.pdb results/ex01/structure_analysis.json
```

This counts residues and atoms per chain with Biopython and compares them with the skill.

- Do they agree? If not, which column differs, and why? (Hint: look at `bio_standard`;
  what else does a crystal structure file contain besides amino acids?)
- Who would have noticed this if you had only read Copilot's summary?

## 4. Is it reproducible? (5 min)

Run the same command again into `results/ex01_rerun/`. Ask Copilot:

> Compare results/ex01/structure_analysis.json and results/ex01_rerun/structure_analysis.json.
> Which fields differ? Ignore nothing; list every difference.

Which differences are harmless (timestamps, paths) and which would worry you?

**Stretch:** ask Copilot to write a pytest test in `tests/` that runs the skill twice on
`data/synthetic/alpha_helix.pdb` and asserts that all scientific values are identical.
Run `python -m pytest -q`.
