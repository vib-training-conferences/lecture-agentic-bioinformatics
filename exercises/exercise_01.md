# Exercise 1 – Anatomy of a good skill: `protein-interactions` on barnase–barstar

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

You need no PyMOL for this exercise. The skill writes PyMOL scripts as text.

---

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
| `evals/evals.json` | | | |
| `requirements.txt` | | | |

**b) Read the frontmatter.** It is the only part the agent always sees.

- Which phrase tells the agent *when* to use the skill?
- Where do the files tell the agent when *not* to use it, and which other skill do they
  name? Search: `grep -rn "pymol-structure" .github/skills/protein-interactions`.
- `SKILL.md` says it needs only the Python standard library. Look at the imports of
  `scripts/analyze_interactions.py` (lines 42–55). Is that fully true? What is
  `requirements.txt` silent about?


### 2. An easy case: by hand, then with the skill (5 min)

Start small, so that you can check every number. The four **salt bridges** between barnase
(chain A) and barstar (chain D) are the whole task.

**a) By hand (2 min).** Open PLIP's readable report `data/plip/1BRS_AD/1BRS_report.txt` and look only at the salt-bridge table.

Alternatively, you can use this one liner in the command line.

```bash
sed -n '/Salt Bridges/,/^$/p' data/plip/1BRS_AD/1BRS_report.txt | grep -v '^+' | cut -d'|' -f2-4,6-8
```

Check the four residue pairs; which barstar residue has the most
partners; which barnase residues it binds. 

**b) With the skill, through the agent (2 min).** The input is a small file in the layout
the skill documents (the same four rows, see the comment in the file). In Copilot Chat
(Agent mode):

> Analyse the short report data/plip/1BRS_AD/1BRS_salt_bridges_skill_format.xml.
> The structure is data/pdb/1BRS.pdb. Make the residue table, the Mermaid graph and the
> PyMOL script. Output to results/ex01/skill_easy/. Show me the command you ran, how many
> interactions it found, and which barstar residue has the most partners.

Check if the skill `protein-interactions` is correctly called.

Before you approve the command, compare it with the script call below. 

Is every option the same? Which did the agent add or leave out?

```bash
python .github/skills/protein-interactions/scripts/analyze_interactions.py \
    --input data/plip/1BRS_AD/1BRS_salt_bridges_skill_format.xml \
    --plip-structure data/pdb/1BRS.pdb --make-mermaid --make-pymol \
    --output results/ex01/skill_easy/
cat results/ex01/skill_easy/interactions_residue_level.csv
```

Confirm additional parsing steps of the JSON outputs.

*Agent did not find the skill?* Type `/skills`, or run the script call yourself.
Then check the agent's answer against the CSV, not against its summary.

**c) Compare (1 min).**

| | By hand | Agent with the skill |
|---|---|---|
| Number of salt bridges | | |
| Barstar residue with most partners | | |
| Extra things you got | | |
| Things the skill did *not* tell you | | |

- Do both agree, and does the agent's answer agree with the CSV? Open `results/ex01/skill_easy/1BRS_AD_interaction_network.md` and find
  the hub.
- What would change if the table had 400 rows instead of 4? Is that where a skill pays off?
- Look at the `distance` column: from which atoms is this distance measured? (The atom
  columns are empty; part 6 returns to this.)

*Keep this file in mind.* It works because it has the layout the skill expects. Part 4 shows
what happens with the file that PLIP writes itself.


### 3. Run PLIP on the whole interface, ask the agent, read the command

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


### 4. Does the skill says "0 interactions": what now? (8 min)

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

### 5. Score the skill before you run it. 

0 = absent, 1 = partly, 2 = clear. 

Write down the file and section where you found the evidence. A score without evidence does not count.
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
