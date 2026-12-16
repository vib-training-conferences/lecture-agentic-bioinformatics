# Lecture plan – proposal v3 for review (16 December 2026)

Status: proposal. Replaces v2 (kept as `docs/lecture_plan_proposal_v2_2026-12-16.md`; v1 as
`docs/lecture_plan_proposal_v1_2026-12-12.md`). `docs/lecture_plan.md` and the `.pptx` decks
are unchanged. **D** = slide number in `20261212-agentic-bioinformatics-lecture.pptx`
(hidden slides counted; the deck was last saved on 16 December 2026, 18:40, and I re-read it
for this version).

Audience: master students in Molecular Biology, subject *Bioinformatics and Omics*; about
40 participants, pairs, 120 min.

**What changed in the request, and what I did.** v2 read "the skill" as
`pymol-structure-visualization`. The skill is `protein-interactions`. New exercise 1 now
dissects that skill (`.github/skills/protein-interactions`) as a good-practice example and uses
it on the 1BRS complex, not on synthetic data. The old exercise 1 (`protein-structure`) is
exercise 2 and stays in the core. The old exercises 2 (`pymol-structure-visualization`,
contacts and hotspots) and 3 (PLIP on 1HSG, a skill bug) are exercises 3 and 4, for fast
pairs only.

**Branch.** `test-solution` is checked out in your main folder with your uncommitted work, and
my session cannot write there. I made the branch `test-solution-v3` in a separate worktree from
the commit of `test-solution` and copied your uncommitted files into it (the three `.pptx`
files were not copied; I did not change them). Nothing is committed. Merge or copy back as
you prefer.

## 1. What changed compared with v2

| Issue in v2 | Change in v3 |
|---|---|
| New exercise 1 was about the wrong skill. | Exercise 1: `protein-interactions` and PLIP on 1BRS chains A and D (`exercises/exercise_01.md`). |
| Core was one exercise of 50 min. | Core is exercise 1 (about 40 min) plus exercise 2 (about 12 min, `protein-structure`). Extensions are exercises 3 and 4. |
| D26–D28 had to be rewritten to show the pymol skill. | They already show `protein-interactions/`. Only small fixes (§3). |
| The skill's PLIP parser fails on PLIP 3 reports. This was only the subject of the old exercise 3, far from the core. | It is now met in exercise 1, part 3: the skill's own Validation rule catches it, and participants continue with a patched *copy*. Exercise 4 derives the fix test-first and compares it with that patch. |
| Real-data values for the pymol skill only. | Real values for `protein-interactions` on 1BRS, all three copies, and 1HSG (§4, `instructor/exercise_01_key.md`). |

## 2. Proposed timetable (120 min)

| Time | Min | Block | Who | Content | Deck |
|---|---|---|---|---|---|
| 0:00–0:03 | 3 | Welcome, start codespaces | All | Pairs form. Everyone does exercise 0 step 1 now. | D1–D3 |
| 0:03–0:20 | 17 | Introduction | Instructor | LLMs sample, verify. Components of agentic use. Guardrails. Skills and their anatomy. Pin and test. | D4–D29 (§3) |
| 0:20–0:25 | 5 | Set-up check | Pairs, helpers | Exercise 0, including `plip --help`. | D30 |
| 0:25–0:33 | 8 | Live demo | Instructor | `protein-structure` on the synthetic helix; approve the command aloud; compare with `expected_quickstart.json`. | D31 |
| 0:33–0:58 | 25 | Practical 1a | Pairs | Exercise 1, parts 1–3: tour and score the skill; make the PLIP report; ask the agent; "0 interactions"; patched copy. | D32, D33 |
| 0:58–1:02 | 4 | Plenary 1 | All | "Which component would you miss most? Which sentence in the skill told you something was wrong?" | D33 (bottom line) |
| 1:02–1:12 | 10 | Break | | Helpers fix stuck codespaces. | D35 (unhide, move before D34) |
| 1:12–1:40 | 28 | Practical 1b | Pairs | Exercise 1, parts 4–6 (about 16 min): Validation rules one by one; second source; methods sentence. Then exercise 2, parts 1–3 (about 12 min). Early pairs: exercise 2 part 4, then exercise 3. | D34, new slide (exercise 2) |
| 1:40–1:45 | 5 | Plenary 2 | All | "Is this a good skill? What would you ask its author to change?" Then code errors vs logic errors. | D36 |
| 1:45–1:55 | 10 | Closing | All | Two or three methods sentences read out. Reproducibility checklist. Pin, verify, record. | D38, D39 |
| 1:55–2:00 | 5 | Feedback, end | All | | D40, D41 |

**Balance:** instructor input 35 min (29 %: introduction, demo, closing), hands-on 53 min
(44 %), plenaries 9 min (8 %), break 10 min (8 %), welcome and set-up 8 min (7 %),
feedback 5 min (4 %).

**Inference, not tested:** the exercises have not been timed with students. Exercise 1 is
the longest I could justify (about 41 min of tasks in 41 min of block time) and leaves no
slack. With 40 people and codespaces, expect 5–10 min lost to environment problems in the
first half. If a pair falls behind, the order to cut is: exercise 1 part 5b (replicates),
exercise 1 part 4.4, then exercise 2 (finish it at home). Exercise 1 part 3 must not be
cut: it holds the main point. Pilot the whole sequence with one colleague.

**Extensions.** Pairs that finish early do exercise 2 part 4, then exercise 3 (about 40 min).
Inference: few pairs, if any, will reach exercise 3 in class, and none will reach exercise 4
(20–25 min). Both are fully usable at home in the same repository. Say so at the start of
practical 1a.

## 3. Introduction (17 min) – what to do with D4–D29

| Deck | Slide | Min | Action |
|---|---|---|---|
| D4 | How do LLMs work? | 1 | Keep. Credit footer stays. |
| D5 | What are LLMs (not) good at? | 1 | Keep. "Our skills are niche code." |
| D6 | From chat-based coding to … | 1 | Keep. |
| D7, D9–D19 | Agents; context and instructions; tools; knowledge; loop; harness; goal | 6 | New block. The notes carry no times: this is my estimate for 12 build-up slides. D8 stays hidden. |
| D20 | Vocabulary and cooking | (incl.) | Keep. D21 (hidden quiz version) is an option for a one-minute retrieval question. |
| D22 | Guardrails | 1 | Keep. Keep image credit. |
| D23–D25 | Agent skills; components; "reusable playbook" | 2 | Keep. D25 is the key sentence. |
| D26 | How to set up a Skill (folder anatomy) | 1.5 | Keep `protein-interactions/`. The tree lists `assets/`, which this skill does not have; its folders are `references/`, `scripts/`, `evals/`. Mark `assets/` as "not in this skill". Exercise 1 part 1 uses this slide. |
| D27 | Agents load skills progressively | 1 | Fix the speaker notes (they are about `AGENTS.md`, not skills) and the asterisk in "5,000*", which has no footnote. The path `protein-interactions/SKILL.md` is right. |
| D28 | How does SKILL.md look like | 1 | Fix the same notes. The frontmatter on the slide differs from the real file (`metadata: author: sinder`, `version: "1.0.0"`, description ending "hand off to"). The file has `version: "1.0"`, `skill-author`, `last-reviewed`, `edam-*`, and no "hand off". Show the real lines; exercise 1 part 1b reads them. |
| D29 | A skill is code you did not write | 2 | Keep. Last line "Exercise 3" → "Exercise 1, part 3: the skill's own rule caught a failure". |

Sum: 3 + 6 + 1 + 2 + 1.5 + 1 + 1 + 2 = 17.5. Trim 30 s from D7–D19.
The deck notes give times only for D4–D6, D22, D23, D29; the new times replace them.

## 4. Exercises

### Exercise 1 – *Anatomy of a good skill: `protein-interactions` on barnase–barstar*

Files: `exercises/exercise_01.md` (participants), `instructor/exercise_01_key.md` (key),
`exercises/ex01_plip3.patch` (hot-fix for a copy), `exercises/ex01_distance_check.py`
(Biopython), `data/plip/1BRS_AD/` (committed PLIP report, fallback). Data: `data/pdb/1BRS.pdb`.

| Part | Min | Participants | Component or quality point | Check that is not the agent's own summary |
|---|---|---|---|---|
| 1 Tour | 10 | Map ten files; read the frontmatter; score nine criteria with evidence | Frontmatter, body, `references/`, `scripts/`, `evals/`, `requirements.txt` | Evidence (file and section) for each score; `grep` for the neighbouring skill; imports vs "standard library only" |
| 2 Make input, ask | 7 | Run PLIP on A–D (about 2 s); count interactions in PLIP's own report; ask the agent; compare its command | Quick Start, Parameters | Reference total (35) from PLIP's XML before the skill runs |
| 3 "0 interactions" | 8 | Read the first Validation bullet and troubleshooting 1.1; inspect the XML; run PLIP without `--chains`; apply the patch to a *copy*; rerun | Validation; troubleshooting; pinned code is not edited | 0 against 35; `<bindingsite>` count 1 against 0 |
| 4 Rules, one by one | 7 | Apply the six Validation bullets to the output; look for what the rules miss | Validation, Outputs | Salt-bridge rule vs HIS102–ASP39; empty atom columns; `.pml` `load` line; `--run-plip` |
| 5 Second source | 6 | Biopython distance; group-centre distance from PLIP's `.txt`; three crystal copies; literature | Methodology §4 | Independent code; replicates; two papers |
| 6 Record | 3 | Methods sentence with tool versions, chain definition and the local change; score again | Provenance, Honesty | The sentence; the change in scores |

**Why this skill is a good example, and why it is not perfect.** It has every component of the
specification: a frontmatter that says when to use it, a body with Quick Start, Workflow,
Parameters, Outputs and Validation; `references/` for the rationale and for troubleshooting;
parser, network and entry script split into three scripts; `evals/` with five tasks, one
negative; author, version, review date, licence. Its Validation section caught its own failure
on PLIP 3 reports. Participants find, with evidence, that it is not perfect (12 points in the
key; the main ones): the parser reads no PLIP 3 report; `--run-plip` hard-codes `--inter A`,
passes `-y` (needs PyMOL) and expects `report.xml`; the atom columns are empty; the
"when not to use" guidance is only in `evals/evals.json`; "standard library only" is true for
the parser, not for the entry script (`packages/bioagent_core`); the salt-bridge rule omits
histidine. That is the lesson: good practice is a checklist you can apply, and a skill that
passes it is still code you did not write.

**Results on 1BRS (PLIP 3.0.1, chains A and D; skill after the patch):** 35 interactions:
8 hydrogen bonds, 4 salt bridges, 6 hydrophobic, 1 π-stack, 16 water bridges. The unpatched
skill returns 0. The same count as PLIP's own XML. B–E: 35 (9, 5, 6, 1, 13 water, plus 1
π-cation); C–F: 33 (10, 5, 5, 1, 10 water, plus 2 π-cation). Top barnase residues in A–D:
HIS102 5, ARG59 4, TYR103 4, ARG83 3, ARG87 3. Salt bridge ARG83–ASP39: PLIP 3.40 Å (between
group centres); Biopython 2.497 Å (closest atoms). Literature: 14 hydrogen bonds (Buckle et
al. 1994); four Ala mutants weaken binding about 10⁴-fold (Schreiber & Fersht 1993; both
claims checked in the PubMed abstracts only). Of the four residues, HIS102 and ARG59 are in
the top two and ARG87 is in the tied top group; LYS27 has 2 (3 in copy C–F).

**Learning outcomes (D2) covered:** 1 (components of agentic use): introduction plus part 1;
2 (delegate through a pinned skill): part 2, and exercise 2; 3 (check with a second tool and
the skill's own validation rules): parts 3–5; 4 (a default changes the result): part 3
(PLIP without `--chains` sees nothing), part 4 (histidine counted as charged), part 6. **Gap:**
outcome 4 is covered less strongly than in v2, where `--include-histidine` was run by hand.
That run is now in exercise 3. If you want outcome 4 in the core, say so in plenary 2
using exercise 1 part 4, item 1 (HIS102–ASP39), or move one command from exercise 3.

### Exercise 2 – *Let the agent parse a structure, then check it* (former exercise 1)

`exercises/exercise_02.md`; skill `protein-structure`; 1BRS; about 12 min (parts 1–3; part 4
"is it reproducible?" optional). Ask the agent, read the JSON, cross-check with
`python -m src.interface_report crosscheck`. Not re-run for this version; its numbers were
not checked here. It follows exercise 1 in block 1b, so it can be cut first.

### Exercises 3 and 4 – extensions

- **Exercise 3** (`exercises/exercise_03.md`, about 40 min): `pymol-structure-visualization`
  on the same interface (former exercise 2, as extended in v2). Part 1 is now a five-minute
  comparison with `protein-interactions`; part 5d compares the two methods (12 against 8
  hydrogen bonds; histidine as charged only in PLIP; paper 14). Key:
  `instructor/exercise_03_key.md`.
- **Exercise 4** (`exercises/exercise_04.md`, 20–25 min): PLIP on 1HSG, the skill returns 0,
  fix test-first, compare the agent's diff with `exercises/ex01_plip3.patch`, record the
  change. With the patch the skill finds 27 interactions on 1HSG (6 hydrogen bonds, 2 salt
  bridges, 15 hydrophobic, 4 water bridges); Asp25 has 2.

## 5. Slide changes

| Deck | Now | Change |
|---|---|---|
| D2 | Timeline: Exercise 1, Exercise 2, "Plenary, then Exercise 3". Notes: "one per practical", "introduction 12 min". | Timeline: Set-up, Demo, **Exercise 1: anatomy of a skill (protein-interactions, 1BRS)**, Plenary, Break, **Exercise 2: parse and check**, Plenary, Closing. Optional line: "Extensions: exercises 3 and 4". Notes: new times (introduction 17 min). |
| D30 | "about 20 passed, 1 xfailed" | "21 passed, 1 xfailed". Add "`plip --help` prints the usage". Notes: the xfailed test is the subject of exercise 4. |
| D31 | Demo on the synthetic helix | Keep. I did not demo `protein-interactions` because the synthetic PLIP report and the 1BRS report both give 0 interactions with the unpatched parser (I ran both), and that discovery belongs to exercise 1. |
| D32 | Three skills, two structures, three checks | Title: *Today: one skill in depth, then parse and check*. Exercise 1 (`protein-interactions`, 1BRS; check: the skill's Validation rules, Biopython, three copies). Exercise 2 (`protein-structure`; check: second parser). Extensions 3 and 4 in small type. Bottom line stays. |
| D33 | Exercise 1: parse, then check | **Replace**: *1 – Anatomy of a skill (parts 1–3)*. Steps: Map the files and score the skill (9 criteria, with evidence) · Make the PLIP report for chains A and D · Ask the agent to run the skill; read its command · "0 interactions": which rule says so? · Patch a copy, not the pinned files. Meta: *Pairs · 25 min · protein-interactions · exercises/exercise_01.md · Offline: data/plip/1BRS_AD*. Notes: 0:33–0:58; check that Copilot passed `--plip-structure` and did not use `--run-plip`. |
| D35 | Coffee break (hidden) | Unhide. **Move it before D34** (the break now follows block 1a). |
| D34 | Exercise 2: hotspots | **Replace**: *1 (cont.) – Check it (parts 4–6)*. Steps: Apply the six Validation bullets · Spot what the rules miss (HIS102, empty atoms, `load` line) · Second source: Biopython, three copies, literature · Write the methods sentence; score again. Meta: *Pairs · 16 min · exercises/exercise_01.md*. |
| New (after D34) | – | *2 – Parse a structure, then check it*: text of the old D33, "Pairs · 12 min · protein-structure · exercises/exercise_02.md · Offline: data/synthetic/alpha_helix.pdb". Results folder `results/ex02/`. |
| D36 | Validation and correctness | Keep for plenary 2. New notes: exercise 1 part 3 (0 interactions) was a *format* error that the skill's rule caught; part 4 (HIS102 as salt bridge, group-centre distance) is a question of *scientific logic*. |
| D37 | Exercise 3 (PLIP on 1HSG) | Move after D41 as hidden *Extension 4*. "Pairs · 20 min" → "Extension · 20–25 min". Add: "Compare your fix with exercises/ex01_plip3.patch". |
| New, hidden after D41 | – | *Extension 3*: text of the old D34 (pymol skill; hotspots; histidine) with "exercises/exercise_03.md" and "Compare with PLIP". |
| D38 | Reproducibility checklist (hidden) | Unhide. Last line: "Exercise 1, part 6: your methods sentence, with tool versions, chains and every local change". Notes: open with two or three read-out sentences. |
| D39–D41 | Pin, verify, record; end; feedback | Keep. Feedback link and presenter name are still open (notes on D40, D41). |

## 6. Repository changes made with this proposal (branch `test-solution-v3`, uncommitted)

| File | Change |
|---|---|
| `exercises/exercise_01.md` | **New** exercise 1 (`protein-interactions`, 1BRS). |
| `exercises/ex01_plip3.patch` | **New**. The instructor patch, with paths relative to the skill folder. Participants can see it. |
| `data/plip/1BRS_AD/` | **New**. PLIP 3.0.1 report for chains A and D (XML, TXT), fallback if `plip` does not run. Described in `data/README.md`, SHA-256 listed there. |
| `exercises/exercise_02.md` | Former exercise 1 (`protein-structure`): core, about 12 min, results in `results/ex02/`. |
| `exercises/exercise_03.md` | Former exercise 2 (`pymol-structure-visualization`), now an extension; part 1 shortened, part 5d (PLIP comparison) added, results in `results/ex03/`. |
| `exercises/exercise_04.md` | Former exercise 3 (PLIP on 1HSG), now an extension; compares with the exercise 1 patch; the prompt names `1HSG_report.xml`. |
| `exercises/ex01_distance_check.py` | Biopython distance (from v2), used in exercises 1 and 3. |
| `exercises/exercise_00_setup.md` | "21 passed"; `plip --help`; fallbacks for exercises 1 and 2; "exercise 4". |
| `instructor/exercise_01_key.md`, `instructor/exercise_03_key.md` | New key for exercise 1; the v2 key renamed and adapted for exercise 3. Exercises 2 and 4 have no key. |
| `instructor/README.md` | Checklist and patch notes updated (tested on 1BRS and 1HSG). |
| `src/interface_report.py`, `tests/test_interface_report.py` | Bug fix and regression test from v2 (duplicate type labels on real data). |
| `tests/test_plip_parser.py` | Text only: "exercise 4", patch name. The `xfail` is unchanged. |
| `data/manifest.tsv`, `data/README.md`, `README.md`, `.devcontainer/devcontainer.json` | Exercise numbers; `data/plip/`; file layout. `demo` removed from 1BRS `used_in`. |
| `docs/lecture_plan.md` | **Not changed.** Replace its timetable and demo script after review. |
| `docs/lecture_plan_proposal_v2_2026-12-16.md` | The previous proposal, kept. |

Test suite: `21 passed, 1 xfailed` (Python 3.14, macOS, not the codespace).

## 7. To check before you accept

- Run exercise 1 once in a fresh codespace (Python 3.12) with the Copilot plan your students
  use. Compare with `instructor/exercise_01_key.md`. My numbers come from Python 3.14 on
  macOS on the command line. No Copilot run was done, so what the agent proposes in part 2
  is a guess. Does it pass `--plip-structure`? Does it try `--run-plip`? Run it three times.
- **PLIP in the codespace.** `requirements-plip.txt` is for `--no-deps`; it is marked untested in
  the repository. I installed PLIP 3.0.1 with `openbabel-wheel` 3.1.1.23 outside the dev
  container. Confirm `plip --help` and the A–D command in the codespace. If it does not run,
  the fallback is `data/plip/1BRS_AD/` (parts 5b and the PLIP run in part 3 then do not work).
- **Handing the patch to participants.** Exercise 1 gives the fix of exercise 4 to everyone,
  and `instructor/` is visible in the repository. I changed exercise 4 to "derive it yourself
  and compare". If you want exercise 4 to stay a surprise, the alternative is to give exercise
  1 a pre-patched copy under another name instead of a patch.
- Exercise 1 is long. Decide which of 4.4, 5b and 4.3 you drop for slower groups.
- Read the two papers before you quote more than their abstracts.
- The `.pml` scripts (both skills) were not run in PyMOL. Not needed for the exercises.
- Exercise 2 and exercise 4 steps were not re-run beyond the commands noted above.
- D2, D26–D28, D30, D32–D35, D37, D38 need editing (§3, §5). I did not edit the deck.
- Logistics from `lecture_plan.md` (Copilot plan, codespace quota, helpers) are unchanged
  and unchecked.
- Reused-slide credits: D4, D5 ("Masoomeh Rahimpour"), D22 and D42 (johnstocker – Magnific.com).
