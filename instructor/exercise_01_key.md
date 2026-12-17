# Exercise 1 – instructor key (`protein-interactions` on 1BRS)

Not for participants. Companion to `exercises/exercise_01.md`.

**How the numbers were obtained.** All commands of the exercise were run on 16 December 2026
on `data/pdb/1BRS.pdb`, pinned skill commit `a1aa507` with the translation patch, PLIP 3.0.1
with `openbabel-wheel` 3.1.1.23, **Python 3.14 on macOS, not the dev container**. The skill
and PLIP are deterministic. **Run the exercise once in a fresh codespace (Python 3.12) and
compare before the lecture.** No Copilot run was done: what the agent proposes (part 2b) is
not tested.

## Reference values

PLIP, chains A (receptor) and D (ligand), `--chains "[['A'],['D']]"`:

| Quantity | A–D | B–E | C–F |
|---|---|---|---|
| Hydrogen bonds | 8 | 9 | 10 |
| Salt bridges | 4 | 5 | 5 |
| Hydrophobic | 6 | 6 | 5 |
| π-stacking | 1 | 1 | 1 |
| π-cation | 0 | 1 | 2 |
| Water bridges | 16 | 13 | 10 |
| **Total** (the part 2a reference) | **35** | **35** | **33** |
| Top barnase residues (skill ranking) | HIS102 5, ARG59 4, TYR103 4, ARG83 3, ARG87 3, SER38 3 | HIS102 6, ARG59 5, ARG83 4, ARG87 3, SER38 3 | ARG59 8, HIS102 5, ARG83 3, LYS27 3, then several at 2 |
| Top barstar residues (A–D) | ASP35 7, ASP39 6, GLU76 4, GLY31 3, GLY43 3, TYR29 3 | | |

- The grep count of part 2a equals the skill's count after the fix (35 = 8 + 4 + 6 + 1 + 16).
- Salt bridges A–D (PLIP distance = between charged-group centres): ARG59–GLU76 3.81,
  ARG83–ASP39 3.40, ARG87–ASP39 3.87, HIS102–ASP39 4.88 Å. In B–E and C–F LYS27–ASP39
  (5.47 and 5.27 Å) appears as well; it is absent in A–D.
- Unpatched skill: **0 interactions** on every report. `--inter D` gives the same A–D result
  as `--chains "[['A'],['D']]"`; the exercise uses `--chains` because it names both sides.
- PLIP without any chain option: a valid but *empty* report (no ligand, 0 binding sites).
  Troubleshooting 1.1, cause 3. The skill's directory input would also not find it, see below.
- Run time: PLIP about 2 s per pair; the skill under 1 s.

## Part by part

**1a. Component map (suggested answers).**

| File | Answers | Reader | Loaded |
|---|---|---|---|
| SKILL.md frontmatter | Is this the right skill? | agent | always (~100 tokens) |
| SKILL.md body | What do I run, in which order, how do I check it? | agent, human | when the task matches |
| references/methodology.md | PLIP schemas, interaction definitions, why the graph is built this way | agent, human | on demand |
| references/troubleshooting.md | Symptom, cause, remedy | agent, human | on demand |
| scripts/analyze_interactions.py | Entry point: collect, parse, summarise, write; optional PLIP call | agent runs it | when executed |
| scripts/plip_parser.py | XML to records; decodes residue labels | code | imported |
| scripts/interaction_network.py | Mermaid graph, PyMOL text, residue statistics | code | imported |
| scripts/alphafold_models.py | Best AlphaFold model by confidence (not used today) | code | imported |
| evals/evals.json | Five example tasks, expected behaviour, one negative | test author / eval harness | never at run time |
| requirements.txt | What to install; says "standard library only" | human, installer | before running |

Say: the folder is the specification of *how to do this task*, split by who needs it and
when. The agent pays tokens only for what it opens.

**1b.**

- "Use when interaction detection, hotspot ranking, PLIP report parsing, interaction network
  visualisation or AlphaFold confidence analysis is requested" is in `description`.
- "When not to use": `SKILL.md` has no such section. `grep` finds `pymol-structure-visualization`
  only in `evals/evals.json` (eval 4, `should_not_trigger`, and eval 3). That is where the
  neighbouring skill is named. A good teaching point: the information exists, but in the
  place the agent does not read at run time.
- Imports: `plip_parser.py` uses only the standard library (true for parsing). The entry
  script imports `bioagent_core` from `packages/` (line 48; it adds `packages` to `sys.path`
  from the repository root, `parents[3]`). `requirements.txt` does not mention it. A skill
  folder copied elsewhere does not run without `PYTHONPATH=…/packages`. In the codespace the
  variable is set by the dev container.

**1c. Scoring.** There is no single right score. My reading, before / after the exercise:

| # | Evidence | Before | After |
|---|---|---|---|
| 1 | *When to Use* list; "not" only in evals | 1 | 1 |
| 2 | *Quick Start* commands; relative to the skill folder; `--run-plip` does not work here (see 4.4) | 2 | 1 |
| 3 | *Parameters* table complete; the chain given to PLIP is hard-coded (`--inter A`) and not listed | 2 | 1 |
| 4 | *Outputs* lists files and columns; the atom columns are empty for PLIP 3 reports; file names carry the folder name | 2 | 1 |
| 5 | *Validation*: six checks; the first one caught the failure | 2 | 2 |
| 6 | `methodology.md`: schemas, criteria, why `linkStyle` per edge, why residues are nodes | 2 | 2 (but see §1 on hydrogens) |
| 7 | `troubleshooting.md`: 6 sections; but claims "standard library only", has no word on PLIP 3 | 1 | 1 |
| 8 | five evals, one negative; evals are prose for a judge, not executable; the parser has no test in the folder | 2 | 1–2 |
| 9 | author, version, last-reviewed, licence, EDAM; no upstream commit, no tested PLIP version (our `skills.lock.json` adds the commit) | 1–2 | 1–2 |

Extra criterion students often find: *independence of the check*; *a tested input example
with expected output* (the skill ships no data, no expected numbers). Both are good answers.

## Part 2 (easy case, by hand versus skill)

Input: `data/plip/1BRS_AD/1BRS_salt_bridges_skill_format.xml`. This is **not** a PLIP file. It is a
teaching extract: the 4 salt bridges of the real PLIP 3.0.1 report (residue numbers, types,
distances), hand-written in the `onf`/`onp` layout that `plip_parser.py` documents. Say so
openly. Reason: every real PLIP 3 report I tried (1BRS, 1HSG, the synthetic one) gives
0 interactions with the pinned parser. The salt-bridge-only extract of the real report
with the nested elements promoted gives "4 interactions" but all residues `UNK?` (silent wrong
result, checked).

Expected (checked with the pinned skill): 4 salt bridges: ARG59–GLU76 (3.81), ARG83–ASP39 (3.40),
ARG87–ASP39 (3.87), HIS102–ASP39 (4.88). Hub: barstar ASP39 with 3 partners (ARG83, ARG87,
HIS102). The CSV has residue columns and distances, empty atom columns, 4 edges in the Mermaid
graph, 6 residues in the `.pml`. Distances are charged-group centres.
Typical answers: the skill adds a table, ranking, graph and script; it does not add atoms or
geometry; by hand is fast for 4 rows, hopeless for 35 or for several structures.
Time: about 5 min. Not timed with students.

## Part 2 (run PLIP, now part 3)

2a: totals as in the table. 2b: expected command as in the exercise. Typical deviations (not
tested with Copilot): it may omit `--plip-structure` (then the `.pml` loads the XML, see 4.3);
it may try `--run-plip` (fails here, see 4.4) or run PLIP itself with a different chain option.
If the agent pipes the XML directory instead of the file, the skill stops with "no report.xml
found": PLIP 3 names the file `1BRS_report.xml`, the skill's directory scan looks for
`report.xml`. That is a second documented-versus-actual difference.

## Part 3

1. *Validation*, first bullet: "`0` records for a non-empty `report.xml` means the schema was
   unrecognised." Troubleshooting 1.1: cause 1 (wrong file) is ruled out (it is
   the XML report, not the HTML or text one). Cause 3 (empty report) is ruled out by the
   grep count of part 2a; the careless PLIP run shows what an empty report is
   (`<bindingsite` count 0, against 1 in the real report): without `--chains` or `--inter`
   PLIP looks for ligands, and 1BRS has none (only water). The parameter decided what could
   be seen. This is the outcome-4 point of exercise 1 (a setting changes the result). Cause 2 (schema mismatch) is the right one.
2. `<bindingsite>` is the first child of `<report>` (line 4); `<interactions>` is inside it
   (line 160), then `<hydrogen_bonds>`. The parser looks for `<interactions>` directly under
   the root (`root.find("interactions")`), so it finds nothing. PLIP 3 also writes the
   residue as child elements (`<resnr>`, `<restype>`, `<reschain>`, `<resnr_lig>` …), and
   `dist_d-a` instead of `dist`.
3. Without the Validation rule the summary "analysis complete, 0 interactions" could be
   passed on as "no interactions at the barnase–barstar interface". The bar for this is low
   for experts, but the log line is one line among many.
4. The patch changes three things: all `<interactions>` blocks are collected; items without
   `onf` are read with the legacy converter; PLIP 3 distance tags are read. Result 35.
   The copy works because `PYTHONPATH` includes `packages/` (and the script looks for it at
   `parents[3]`, which in `results/ex01/skill_fixed/scripts/` is `results/`).
   The pinned tree is unchanged; `test_vendored_skills_match_lock` passes.
   `find … -name __pycache__` is there to keep the diff clean.

## Part 4

Validation table (after the fix):

| Rule | Result |
|---|---|
| Record count | 35 = PLIP: pass. |
| Label integrity | `resnr` integers, three-letter `resname`: pass. |
| Hotspot plausibility | Barnase: HIS102 5, ARG59 4, TYR103 4, ARG83 3, ARG87 3, SER38 3, SER57 3: pass. Barstar: ASP35 7, ASP39 6, GLU76 4: pass. The rule is written for ligands; for a protein–protein interface it is easy to meet. |
| Type cross-check | 3 of 4 are ARG against ASP/GLU. **HIS102–ASP39 (4.88 Å)** is not on the rule's list (ARG/LYS vs ASP/GLU). `methodology.md` §4 lists HIS as positive, and PLIP treats it so (`PROTISPOS`). So the methodology is closer to PLIP; the rule in `SKILL.md` is incomplete. Also 4.88 Å is a group-centre distance, near PLIP's 5 Å limit. |
| Network integrity | 35 `linkStyle` lines, 35 edges (`-.->`): pass. |

Closer look:

1. As in the table. This is the histidine question again; with exercise 3 the other skill
   handles it with `--include-histidine`.
2. 0 rows have a receptor atom (columns are empty; the ligand atom column too). The
   *Outputs* table promises "atom". Rows 1 and 2 of the XML are the same atom pair
   (donor idx 207 / acceptor 2922, and the reverse; `protisdon` True / False): PLIP lists a
   threonine hydroxyl–lysine amine bond in both orientations. Without the atom columns
   the CSV shows two identical rows. Whether that is "two bonds" or one counted twice is a
   PLIP convention; I did not check PLIP's documentation. The count of 8 H-bonds includes both.
3. The first line is `load data/pdb/1BRS.pdb, model` if the structure was given with
   `--plip-structure`; without it the skill writes `load …/1BRS_report.xml, model`: PyMOL
   cannot read an XML report as a structure. (Checked in the generated text; not run in PyMOL.)
4. `_run_plip` runs `plip -f <structure> --inter A -v -t -x -y -o <dir>`: chain A is hard-coded
   as the ligand/peptide, `-y` asks PLIP for PyMOL session files, which fails in the
   codespace ("PyMOL is required for the --pics and --pymol option"; observed on the
   preparation machine without PyMOL), and the code then looks for `report.xml`, whereas
   PLIP 3 writes `1BRS_report.xml`. So `--run-plip` fails here for two or three reasons.
   Do not trust it on 1BRS; run PLIP yourself, as in part 2.

## Part 5

a) Biopython: ARG83 NH2 – ASP39 OD1 2.497 Å (closest atoms). PLIP: 3.40 Å, which is the
distance between the centres of the guanidinium and the carboxylate group; from the
coordinates in `1BRS_report.txt`: (28.561, 41.983, 13.072) and (28.346, 39.790, 10.479) give
3.40. Both are right; they measure different things. Compare the atom–atom distance with the
hydrogen-bond band, and the group-centre distance with PLIP's salt-bridge limit (5 Å,
`methodology.md` §4). Other pairs: ARG59–GLU76 2.965 vs 3.81; HIS102–ASP39 2.805 vs 4.88.

b) Replicates: see the reference table. Same in all three: hydrophobic about 5–6, one
π-stack, hotspots HIS102, ARG59, ARG83 near the top. Different: salt bridges (4, 5, 5;
LYS27–ASP39 only in B–E and C–F), hydrogen bonds (8, 9, 10), water bridges (16, 13, 10) and
π-cation (0, 1, 2). Water bridges depend on which crystal waters are modelled; the
differences are plausible for independent copies at 2.0 Å. **Inference, not tested:** that is
the cause of the spread in water bridges.

c) PLIP, A–D: 8 hydrogen bonds; Buckle et al. report 14. The methods differ (PLIP: its
distance and angle criteria on a structure with added hydrogens; the paper: its own criteria
on the 2.0 Å structure). Not comparable without reading both methods. Methodology §1 says
the structure must contain hydrogens and that X-ray structures need them added with
`pdb2pqr` or `reduce`; PLIP 3.0.1 adds polar hydrogens itself unless `--nohydro` is given
(`plip --help`, option `--nohydro`). The documentation and
the tool disagree; the PLIP text is the one to trust.
Hotspots (A–D): HIS102 (rank 1) and ARG59 (rank 2) are in the top two; ARG87 has 3
(tied for 4th to 7th with ARG83, SER38, SER57); LYS27 has 2 (about 9th). In C–F LYS27 has 3
and ranks fourth. A ranking by count is not a ranking by ΔΔG (this ties to Schreiber &
Fersht 1993, whose abstract states the 10⁴-fold effect of the four Ala mutants; checked on
PubMed, PMID 8494892 for that abstract; Buckle et al., PMID 8043575, abstract: 14 hydrogen
bonds). Read the papers before you quote more than the abstracts.

## Part 6

Example sentence: "Interactions between barnase (chain A) and barstar (chain D) of PDB
entry 1BRS were assigned with PLIP 3.0.1 (`--chains "[['A'],['D']]"`) and summarised with the
skill `protein-interactions` (version 1.0, pinned commit a1aa507, with a local change to
`plip_parser.py`: nested `<bindingsite>` and PLIP 3 distance tags). Hydrogens were added by
PLIP. The result was checked against PLIP's own report (35 interactions) and the other two
crystal copies."

Good criteria to add (students): independence of the check; a worked example with expected
output; versioned compatibility with the tool the skill reads (here: PLIP version).

## Known defects and open points (found while preparing)

Use these as the "what would you ask the author to change" answers; do not present the skill
as bad. It does what its Validation section says, and it caught its own failure.

1. The parser does not read PLIP 3.x reports (nested `<bindingsite>`). Fixed in a copy
   (`exercises/ex01_plip3.patch`) and in exercise 4.
2. `--run-plip` hard-codes `--inter A`, passes `-y` (needs PyMOL) and expects `report.xml`.
3. Directory input scans for `report.xml`; PLIP 3 names the file `<id>_report.xml`.
4. Atom columns of the CSV are empty for PLIP 3 reports; `SKILL.md` promises them.
5. `SKILL.md` says "standard library only"; the entry script needs `packages/bioagent_core`.
6. Salt-bridge rule (ARG/LYS vs ASP/GLU) omits HIS, whereas methodology §4 and PLIP include it.
7. Methodology §1 says hydrogens must be present; PLIP adds them by default.
8. `.pml` first line loads the XML unless `--plip-structure` is given.
9. "Receptor" and "ligand" are the only role names; for a protein–protein interface, say what
   you chose. (Also: the skill's `evals.json` eval 4 sends protein–protein cases to another skill.)
10. `SKILL.md` frontmatter: the closing `---` is after the first heading (the heading sits
    inside the YAML block, where it reads as a comment). Not harmful; it is in the upstream file.
11. Methodology §8 pLDDT band "< 70 very high": translation of an upstream error (marked with
    a translator's note). Not used in this exercise.
12. Deck D28 shows `author: sinder`, `version: "1.0.0"` in a short `metadata` block; the file has
    `skill-author` and `version: "1.0"`. Adjust the slide or say "abridged".

## Timing and fallbacks

- Block 1 (25 min): tour 10, run 7, the "0", the empty-report run and the patch 8. Block 2 (parts 4–6, about 16 min,
  before exercise 2): rules 7, second source 6, methods sentence 3. This is tight. Part 5b
  (replicates) and 4.4 are the first to skip. Part 3 is the one you must not skip.
  **Not timed with students.**
- Without `plip`: `cp -r data/plip/1BRS_AD results/ex01/plip_AD`. Parts 5b (replicates)
  then need PLIP; skip it.
- No network is needed for the exercise itself.
- If the agent says it cannot find the skill: `/skills`, then name the skill in the prompt.
