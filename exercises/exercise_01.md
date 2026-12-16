# Exercise 1 – Anatomy of a good skill: `protein-interactions` on barnase–barstar (about 41 min)

**Skill:** `protein-interactions` (reads a PLIP report; ranks hotspot residues; writes a
Mermaid graph and a PyMOL script)
**Data:** `data/pdb/1BRS.pdb`: barnase (chains A, B, C) bound to barstar (chains D, E, F).
The asymmetric unit holds three copies of the complex: A–D, B–E and C–F.
**Format:** pairs. One laptop drives, one reads. Block 1 is parts 1–3 (25 min),
block 2 is parts 4–6 (16 min). Exercise 2 follows in block 2.

**Learning goals**

1. Name the components of an Agent Skill and say what each file is for.
2. Judge a skill against a short quality checklist, with evidence from its files.
3. Run the skill, and use *its own* validation rules to recognise a wrong result.
4. Check the result with a second source, and write down what you did.

**What is PLIP?** The *Protein–Ligand Interaction Profiler* assigns non-covalent
interactions (hydrogen bonds, salt bridges, hydrophobic contacts, π-stacking, water bridges)
to a structure. Version 3 (2025) also handles protein–protein interfaces. Here barnase (chain A)
is the "receptor" and barstar (chain D) is the "ligand". The skill does not run the
analysis itself: it *reads PLIP's XML report* and turns it into tables and figures.

You need no PyMOL for this exercise. The skill writes PyMOL scripts as text; you read them.

---

## Block 1

### 1. Tour of the skill folder (10 min)

```bash
find .github/skills/protein-interactions -type f -not -name '*.pyc' | sort
wc -l .github/skills/protein-interactions/SKILL.md
```

**a) Map the components.** Open each file for about 45 seconds. Do not read every line.
Fill in the table. Slide 27 (progressive loading) helps with the last column.

| File | Which question does it answer? | Who reads it: agent, human, code, or test? | Loaded when? |
|---|---|---|---|
| `SKILL.md` (frontmatter) | | | |
| `SKILL.md` (body) | | | |
| `references/methodology.md` | | | |
| `references/troubleshooting.md` | | | |
| `scripts/analyze_interactions.py` | | | |
| `scripts/plip_parser.py` | | | |
| `scripts/interaction_network.py` | | | |
| `scripts/alphafold_models.py` | | | |
| `evals/evals.json` | | | |
| `requirements.txt` | | | |

**b) Read the frontmatter.** It is the only part the agent always sees.

- Which phrase tells the agent *when* to use the skill?
- Where do the files tell the agent when *not* to use it, and which other skill do they
  name? Search: `grep -rn "pymol-structure" .github/skills/protein-interactions`.
- `SKILL.md` says it needs only the Python standard library. Look at the imports of
  `scripts/analyze_interactions.py` (lines 42–55). Is that fully true? What is
  `requirements.txt` silent about?

**c) Score the skill before you run it.** 0 = absent, 1 = partly, 2 = clear. Write down
the file and section where you found the evidence. A score without evidence does not count.
Leave the last column empty until part 6.

| # | Criterion | Score now | Evidence (file, section) | Score after part 6 |
|---|---|---|---|---|
| 1 | **Trigger.** Says when to use it and when not to; names the neighbouring skills. | | | |
| 2 | **Runnable.** A copy-and-paste command for a real input. | | | |
| 3 | **Parameters.** Every option has a default and a meaning. | | | |
| 4 | **Outputs.** Each output file is named; columns are listed. | | | |
| 5 | **Validation.** Expected numbers that let you recognise a wrong result. | | | |
| 6 | **Rationale.** Explains *why* a rule is as it is, not only what it is. | | | |
| 7 | **Honesty.** States its limits and typical misuse. | | | |
| 8 | **Tests.** Example tasks with expected behaviour, including one where the skill must *not* trigger. | | | |
| 9 | **Provenance.** Author, version, review date, licence, dependencies. | | | |

### 2. Make the input, ask the agent, read the command (7 min)

**a) Run PLIP on the interface.** It takes a few seconds.

```bash
mkdir -p results/ex01
plip -f data/pdb/1BRS.pdb -x -t -q -o results/ex01/plip_AD --chains "[['A'],['D']]"
ls results/ex01/plip_AD
```

*No `plip` in your codespace?* Use the report that is committed in the repository:
`cp -r data/plip/1BRS_AD results/ex01/plip_AD`

PLIP writes `1BRS_report.xml` (machine-readable) and `1BRS_report.txt` (readable).
**Predict first:** count what PLIP found, per type, in its own report:

```bash
for t in hydrogen_bond salt_bridge hydrophobic_interaction pi_stack pi_cation_interaction \
         water_bridge halogen_bond metal_complex; do
  printf "%-24s %s\n" $t $(grep -c "<$t " results/ex01/plip_AD/1BRS_report.xml)
done
```

Write the total down: ______. This is your reference for the rest of the exercise.

**b) Ask the agent.** In Copilot Chat (Agent mode):

> Use the protein-interactions skill on the PLIP report results/ex01/plip_AD/1BRS_report.xml.
> The structure is data/pdb/1BRS.pdb. Make the Mermaid graph and the PyMOL script.
> Output to results/ex01/skill_raw/. Show me the command you ran and how many
> interactions it found.

Before you approve the command, compare it with this one. Read it aloud to your partner.

```bash
python .github/skills/protein-interactions/scripts/analyze_interactions.py \
    --input results/ex01/plip_AD/1BRS_report.xml --plip-structure data/pdb/1BRS.pdb \
    --make-mermaid --make-pymol --output results/ex01/skill_raw/
```

- Which options did the agent choose that you did not ask for?
- Did the agent offer `--run-plip`? Do not approve it for now; see part 4.

### 3. The skill says "0 interactions": what now? (8 min)

The log ends with `0 interaction(s) in total`. Your reference from part 2 is not zero.

1. Read the *first bullet* of the **Validation** section in `SKILL.md`. What does it say a
   result of `0` means for a non-empty report? Then read `references/troubleshooting.md`,
   section 1.1. Which of the three causes can you rule out at once? To see what cause 3
   (an *empty* report) looks like, run PLIP once without a chain option and count the
   binding sites in both reports:

   ```bash
   plip -f data/pdb/1BRS.pdb -x -q -o results/ex01/plip_nochain
   grep -c "<bindingsite" results/ex01/plip_nochain/1BRS_report.xml results/ex01/plip_AD/1BRS_report.xml
   ```

   Why does PLIP find nothing here? Which parameter decided what the analysis could see?
2. Look at the structure of the XML:

   ```bash
   grep -n "<bindingsite\|<interactions>\|<hydrogen_bonds>" results/ex01/plip_AD/1BRS_report.xml
   ```

   Compare with `references/methodology.md`, section 2 (the two schemas the parser knows).
   Where is `<interactions>` in this file, and where does the parser look for it?
3. **A skill that told you it failed.** The skill has no automatic test for this, but its
   Validation section caught the problem. What would have happened if you had read only
   the agent's summary ("analysis complete")?

**Work on a copy, never on the pinned files.** The skill is vendored and hash-checked
(slide 29). Apply the class hot-fix to a *copy* and run the copy:

```bash
cp -r .github/skills/protein-interactions results/ex01/skill_fixed
find results/ex01/skill_fixed -name __pycache__ -prune -exec rm -rf {} +
patch -p1 -d results/ex01/skill_fixed < exercises/ex01_plip3.patch

python results/ex01/skill_fixed/scripts/analyze_interactions.py \
    --input results/ex01/plip_AD/1BRS_report.xml --plip-structure data/pdb/1BRS.pdb \
    --make-mermaid --make-pymol --output results/ex01/skill_fixed_AD/
diff -ru .github/skills/protein-interactions results/ex01/skill_fixed | head -50
```

- Does the number now match your reference from part 2?
- Read the diff: which three things changed? (Exercise 4 lets you find this fix yourself.)

**Stop here for plenary 1.** Keep your table from part 1 open.

---

## Block 2

### 4. Apply the Validation section, rule by rule (7 min)

All commands use `results/ex01/skill_fixed_AD/`. The structure is called `plip_AD`
because the skill names it after the folder.

```bash
ls -l results/ex01/skill_fixed_AD/
head -4 results/ex01/skill_fixed_AD/interactions_residue_level.csv
python - <<'PY'
import json
d = json.load(open("results/ex01/skill_fixed_AD/interaction_analysis.json", encoding="utf-8"))
s = d["structures"][0]["summary"]
print({k: v for k, v in s["by_type"].items() if v})
for side in ("top_receptor_residues", "top_ligand_residues"):
    print(side, [(r["label"], r["count"]) for r in s[side][:6]])
PY
```

Go through the six bullets of *Validation* and write *pass*, *fail* or *cannot tell*:

| Rule in `SKILL.md` | Your check | Result |
|---|---|---|
| Record count sanity | Is the total equal to your reference from part 2? Are the per-type counts equal? | |
| Residue label integrity | Are `resnr` values integers and `resname` three letters? (CSV, first rows) | |
| Hotspot plausibility (≥ 3 interactions) | Which receptor residues reach 3? Which barstar residues? | |
| Type cross-check | `grep salt_bridges results/ex01/skill_fixed_AD/interactions_residue_level.csv \| cut -d, -f4-6,8-10,12` | |
| Network graph integrity | `grep -c linkStyle results/ex01/skill_fixed_AD/plip_AD_interaction_network.md` against the edge count `grep -c -- '-\.->' …` (same file) | |
| AlphaFold confidence | not applicable here | n/a |

Then look more closely, as a reviewer would:

1. **Salt bridges.** Is each pair ARG/LYS against ASP/GLU, as the rule says? One row is
   different. Which? Does the rule list that residue? Read `references/methodology.md` §4
   (salt bridge). Which text describes what PLIP does better, `SKILL.md` or the methodology?
2. **Atoms.** The *Outputs* table promises an "atom" column. Check:
   `awk -F, 'NR>1 && $7!=""' results/ex01/skill_fixed_AD/interactions_residue_level.csv | wc -l`.
   How many rows have a receptor atom? Two rows say LYS27–THR42 at 2.95 Å. Can you tell
   whether they are two bonds or a duplicate? (Where would you look? Try
   `grep -n -A14 'hydrogen_bond id="[12]"' results/ex01/plip_AD/1BRS_report.xml`.)
3. **PyMOL script.** `head -3 results/ex01/skill_fixed_AD/plip_AD_annotation.pml`. What
   does the `load` line load? (Compare the first run in `results/ex01/skill_raw/`; the agent
   may not have passed the structure. What would PyMOL then try to open?)
4. **`--run-plip`.** In `analyze_interactions.py` find `_run_plip` (around line 119). Which
   chain does it pass to PLIP as ligand, which extra options does it add, and what file
   name does it expect for the report? Compare with part 2. Would you trust `--run-plip`
   on 1BRS?

### 5. Check with a second source (6 min)

**a) One distance, computed another way.** PLIP reports the ARG83–ASP39 salt bridge at
3.40 Å. Measure the closest atoms with Biopython (no skill code):

```bash
python exercises/ex01_distance_check.py data/pdb/1BRS.pdb A 83 D 39
sed -n '/Salt Bridges/,$p' results/ex01/plip_AD/1BRS_report.txt | grep -E "^\| (59|83) " | cut -c1-12,60-200
```

The two last columns of the report are the coordinates of the *centres of the two charged
groups*. Compute the distance between them yourself, for example with
`python -c "import math; print(math.dist((x1,y1,z1),(x2,y2,z2)))"`.
Why do 3.40 Å and Biopython's distance differ? Which is "right"? Which would you compare
with the 2.6–3.2 Å band for hydrogen bonds?

**b) Three copies of the same complex.** Treat the three crystal copies as replicates.

```bash
for p in AD BE CF; do
  a=${p:0:1}; b=${p:1:1}
  [ -d results/ex01/plip_$p ] || plip -f data/pdb/1BRS.pdb -x -q -o results/ex01/plip_$p --chains "[['$a'],['$b']]"
  python results/ex01/skill_fixed/scripts/analyze_interactions.py \
      --input results/ex01/plip_$p/1BRS_report.xml --plip-structure data/pdb/1BRS.pdb \
      --output results/ex01/skill_fixed_$p/ >/dev/null 2>&1
done
python - <<'PY'
import json
for p in ("AD", "BE", "CF"):
    d = json.load(open(f"results/ex01/skill_fixed_{p}/interaction_analysis.json", encoding="utf-8"))
    s = d["structures"][0]["summary"]
    print(p, s["total"], {k: v for k, v in s["by_type"].items() if v})
    print("   top barnase:", [(r["label"], r["count"]) for r in s["top_receptor_residues"][:5]])
PY
```

- Which counts are the same in all three copies? Which differ, and which of the differences
  would you call noise from a 2.0 Å crystal structure?

**c) The literature.** Buckle, Schreiber & Fersht (1994, *Biochemistry* 33:8878,
doi:10.1021/bi00196a004) report 14 hydrogen bonds between barnase and barstar.
Schreiber & Fersht (1993, *Biochemistry* 32:5145, doi:10.1021/bi00070a025) report that
mutating barnase Lys27, Arg59, Arg87 or His102 to alanine weakens binding about
10 000-fold.

- How many hydrogen bonds does PLIP report in the A–D copy? Is that "the same" number?
  What does PLIP add to the structure before it decides? (`plip --help`, option `--nohydro`.)
  What does `references/methodology.md` §1 say instead?
- Are the four residues among the top barnase hotspots of A–D? Where in the ranking?
- "Hotspot" here means *many interactions*. It does not mean *large energy change on
  mutation*. Why does that matter when you write the results?

### 6. Write it down, then score again (3 min)

Complete the sentence with your own values:

> Interactions between barnase (chain ___) and barstar (chain ___) of PDB entry ____ were
> assigned with PLIP (version ___; `--chains ___`) and summarised with the skill
> `protein-interactions` (version ___, pinned commit ___, **with a local change to
> ___**). Hydrogens were added by ___. The result was checked against ___ (PLIP's own
> report) and ___ (second tool or replicates).

Do not report an interaction count without the tool version, the chain definition and
every change you made to the skill.

Finally, fill in the last column of the table in part 1c. **Which scores changed after
you ran the skill?** Which criterion would you add for a skill that you will cite in
a paper?

---

## Plenary questions

After block 1: *Which component of the skill would you miss most if it were gone? Which
sentence in the skill told you that something was wrong?*

After block 2: *Is this a good skill? What makes it good, and what would you ask its
author to change? Which of your checks did not need the agent at all?*

## Next

- **Exercise 2:** `protein-structure` on 1BRS with a Biopython cross-check (core).
- **Exercises 3 and 4** are extensions for pairs that finish early.
