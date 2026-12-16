# Exercise 3 (extension) – A second skill on the same interface, and a comparison with PLIP (about 40 min)

**Skill:** `pymol-structure-visualization` (inter-chain contacts, hotspots, PyMOL scripts)
**Data:** `data/pdb/1BRS.pdb`, barnase (chains A, B, C) with barstar (chains D, E, F).
Offline fallback: `data/synthetic/two_chain_complex.pdb` (chains A and B; reference values
in `data/synthetic/expected_quickstart.json`).
**For:** pairs who have finished exercises 1 and 2. Not required; fully usable at home. Allow
about 40 min; if you are short of time, skip parts 4.5, 4.6 and 5b.
**Format:** pairs. One laptop drives, one reads.
**Learning goals**

1. Compare two skills for the same task and judge each against the checklist of exercise 1.
2. Run a geometric contact analysis through the agent, then check the result with a second
   tool, the skill's own validation rules, and the PLIP result of exercise 1.
3. Report the parameters that changed the biology.

You need no PyMOL for this exercise. The skill writes PyMOL scripts as text; you read them.

---

### 1. Same complex, other skill: what is different? (5 min)

In exercise 1 the skill read a PLIP report. This skill works directly from the PDB file
(a *geometric* contact analysis) and needs no PLIP. Look at the folder, then at the table
you filled in for exercise 1:

```bash
find .github/skills/pymol-structure-visualization -type f -not -name '*.pyc' | sort
```

- Which files exist here that `protein-interactions` does not have? Which files does
  `protein-interactions` have that this skill does not? (Think about `scripts/`.)
- Find the section that tells the agent when *not* to use the skill. In exercise 1 you had
  to search for this. Score this skill on criterion 1 (*Trigger*) and on criterion 7 (*Honesty*)
  with the table from exercise 1. Is it better or worse than `protein-interactions`?
- `evals/evals.json` of `protein-interactions` sends "a two-chain complex without a PLIP
  report" to **this** skill. Does that match what you did in exercise 1?

### 2. Ask the agent, then read the command (8 min)

In Copilot Chat (Agent mode):

> Use the pymol-structure-visualization skill on data/pdb/1BRS.pdb for chains A and D.
> Exclude waters and other HETATM records. Generate the Mermaid network and both PyMOL
> scripts. Output to results/ex03/pair_AD/. Show me the command you ran.

Before you approve the command, compare it with this one. Read it aloud to your partner.

```bash
python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input data/pdb/1BRS.pdb --chains A D --exclude-hetero \
    --make-mermaid --make-pymol --make-pymol-contacts --output results/ex03/pair_AD/
```

- Which options did the agent choose that you did not ask for?
- Which chains did it use? (The skill reads chain identifiers from the file; it does not
  assume `A` and `B`.)

Check the pairing: chains A and D must touch, and A must not touch E or F. The skill
can tell you (step 3).

### 3. Predict, then compare; then a wrong run (5 min)

**Predict first.** Read the *Validation* section of `SKILL.md`. Write down, before you open
any output file:

- how many hydrogen bonds you expect for a protein–protein interface: ______
- the distance bands you expect for hydrogen bonds and salt bridges: ______

Now read the log lines the command printed (or `contact_summary.csv`).
Does the hydrogen-bond count fall inside the expected range?

**Now run it the careless way.** Same input, no chains, no filter:

```bash
python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input data/pdb/1BRS.pdb --output results/ex03/careless/
cat results/ex03/careless/contact_summary.csv
python - <<'PY'
import json
d = json.load(open("results/ex03/careless/contacts.json", encoding="utf-8"))
print(d["summary"]["per_chain_pair"])
PY
```

- Compare the totals with your first run. Which number would you put in a paper?
- Which chain pairs appear? Which of them are barnase–barnase, and what could they be?
- What does `Ligand_contact` count here? (1BRS has no ligand. Look at the `HETATM` lines:
  `grep '^HETATM' data/pdb/1BRS.pdb | cut -c18-20 | sort | uniq -c`.)

---

### 4. Read every output file (7 min)

Return to `results/ex03/pair_AD/`. Match each file to the *Outputs* list in `SKILL.md`.

```bash
ls -l results/ex03/pair_AD/
head -5 results/ex03/pair_AD/contacts.csv
cat results/ex03/pair_AD/contact_summary.csv
```

Answer from the files, not from memory:

1. How many contact pairs are there, and how many have no type at all (empty
   `Interaction_Type`)? Use
   `awk -F, 'NR>1 && $10==""' results/ex03/pair_AD/contacts.csv | wc -l`.
   What does "untyped" mean for the skill? (Hint: `SKILL.md`, *Overview*.)
2. The per-type counts add up to more than the number of typed pairs. Why? Which two
   columns of `contacts.csv` show the reason?
3. **Hand review, as the skill guide asks.** List the salt bridges:
   `grep Salt_bridge results/ex03/pair_AD/contacts.csv | cut -d, -f3,4,6,7,8,10,11`.
   Is each pair LYS/ARG against ASP/GLU? Are the distances in the band you wrote down?
   Why is `Interaction_Type` *not* `Salt_bridge` for these rows?
4. Look at the untyped contacts closer than 3.5 Å:
   `awk -F, 'NR>1 && $10=="" && $8<3.5 {print $3,$4,$6,$7,$8}' results/ex03/pair_AD/contacts.csv`.
   Pick the closest one. Which atoms touch? (You will find out in part 5.) What would the
   skill need to know to give it a type?
5. Open `visualize_contacts.pml` and `draw_contacts.pml` as text. They are generated,
   not run. Which line must you edit before PyMOL can use them? (The skill's
   `references/troubleshooting.md`, symptom 3.4, says.) If you have PyMOL on your own
   laptop, you may try. Tell your instructor what happened.
6. Optional: paste `contact_network.mmd` into a `mermaid` code block in a Markdown file
   and open the preview.

### 5. Check with a second tool, and with the structure's other copies (10 min)

**a) One distance, independent code.** The skill's *Validation* section says to re-derive
a distance. PyMOL is not in the codespace, so use Biopython:

```bash
python exercises/ex01_distance_check.py data/pdb/1BRS.pdb A 83 D 39
```

Compare with `Min_Distance` in `contacts.csv` for ARG 83 – ASP 39. Now do the closest
untyped contact from part 4, question 4. Which atom names appear? Backbone atoms are
called `N`, `CA`, `C`, `O`.

**b) Three copies of the same complex.** 1BRS has three barnase–barstar complexes in the
crystal. Treat them as replicates.

```bash
for p in "A D" "B E" "C F"; do set -- $p
  python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
      --input data/pdb/1BRS.pdb --chains $1 $2 --exclude-hetero \
      --output results/ex03/pair_$1$2/ --quiet
done
for d in AD BE CF; do
  echo "== $d"; cat results/ex03/pair_$d/contact_summary.csv | cut -d, -f1,3
  python -m src.interface_report hotspots results/ex03/pair_$d/contacts.csv --top 6
done
```

- Do the three pairs give the same type counts? The same top barnase residues?
- Which differences would worry you? Which are expected for independent copies in a crystal?

**c) The literature.** Buckle, Schreiber & Fersht (1994, *Biochemistry* 33:8878,
doi:10.1021/bi00196a004) report 14 hydrogen bonds between barnase and barstar.
Schreiber & Fersht (1993, *Biochemistry* 32:5145, doi:10.1021/bi00070a025) report that
mutating barnase Lys27, Arg59, Arg87 or His102 to alanine weakens binding about
10 000-fold.

- How many hydrogen bonds does the skill report? Is that "the same" number? Think about
  what each method uses to decide (see `references/methodology.md`, section 8).
- Are the four residues among the barnase hotspots? Where in the ranking?
- "Hotspot" here means *many contacts*. It does not mean *large energy change on mutation*.
  Why is that difference important when you write the results?

**d) Compare with PLIP (exercise 1).** Same interface, two methods. Fill in:

| | This skill (A–D) | PLIP via `protein-interactions` (A–D) | Paper |
|---|---|---|---|
| Hydrogen bonds | | | 14 |
| Salt bridges (which residue pairs?) | | | |
| Top barnase residues | | | |

`grep Salt_bridge results/ex03/pair_AD/contacts.csv | cut -d, -f3,4,6,7` lists the
salt bridges here; those of PLIP are in `results/ex01/skill_fixed_AD/interactions_residue_level.csv`.
Which salt bridge does only one method find? Which default explains one of the differences
(see part 6)? Which method would you use for a hydrogen-bond table in a paper, and why?

*Stretch (agent):* ask Copilot to write an independent brute-force check of all residue
pairs within 6 Å between chains A and D, compare it with `contacts.csv`, and add a pytest
test. Review the code before you run it. Does it use any code from the skill?

### 6. One default, different chemistry; then write it down (8 min)

By default the skill treats histidine as neutral. Rerun with histidine counted as positive,
and with a tighter cut-off:

```bash
python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input data/pdb/1BRS.pdb --chains A D --exclude-hetero --include-histidine \
    --output results/ex03/his_positive/ --quiet
diff results/ex03/pair_AD/contacts.csv results/ex03/his_positive/contacts.csv

python .github/skills/pymol-structure-visualization/scripts/analyze_contacts.py \
    --input data/pdb/1BRS.pdb --chains A D --exclude-hetero --max-distance 4.0 \
    --output results/ex03/maxdist4/ --quiet
cat results/ex03/maxdist4/contact_summary.csv | cut -d, -f1,3
```

- Which rows changed with `--include-histidine`? Which residue is it? Why does this
  residue matter for barstar binding? (Schreiber & Fersht 1993, above.)
- With `--max-distance 4.0` the total drops a lot. Which type counts did *not* change, and
  which did? Why? (`SKILL.md`, *Contact Types*; `references/troubleshooting.md`, *Misuse 2*.)
- `SKILL.md` and `references/methodology.md` give different numbers for the fraction of
  histidine that is protonated at pH 7.4. Calculate it yourself:
  fraction = 1 / (1 + 10^(pH − pKa)), with pKa 6.0. Which document is right?

**Write the methods sentence.** Complete it with your own values:

> Inter-chain contacts between barnase (chain ___) and barstar (chain ___) of PDB entry
> ____ were computed with the skill `pymol-structure-visualization` (version ___,
> pinned commit ___ ), options: `--chains ___ --exclude-hetero`, maximum distance ___ Å,
> histidine ___ . Contacts were typed by residue chemistry, without hydrogen positions or
> angles, and were checked against ___ (second tool) and ___ (replicates).

Do not report a contact count without the parameters that produced it.

---

## Questions for the closing

*Which setting would you report, and how do you justify it? Which of your checks did not
need the agent at all? When would you choose this skill, and when `protein-interactions`?*
