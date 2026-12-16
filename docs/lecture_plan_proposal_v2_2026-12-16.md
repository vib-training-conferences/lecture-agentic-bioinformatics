# Lecture plan – proposal v2 for review (16 December 2026)

Status: proposal. Replaces the draft of 12 December (kept as
`docs/lecture_plan_proposal_v1_2026-12-12.md`). `docs/lecture_plan.md` and the `.pptx` decks
are unchanged. **D** = slide number in `20261212-agentic-bioinformatics-lecture.pptx`
(hidden slides counted).

Audience: master students in Molecular Biology, subject *Bioinformatics and Omics*; about
40 participants, pairs, 120 min.

**How I read the request.** "The skill protein-visualisations" is `pymol-structure-visualization`
(there is no skill of that exact name in the repository). New exercise 1 is about that skill
on 1BRS. The former exercises 1 (`protein-structure`) and 3 (`protein-interactions`, PLIP)
become exercises 2 and 3, extensions for fast pairs. The former exercise 2 (contacts, hotspots,
histidine) is absorbed into exercise 1. If you meant a different assignment, tell me.

## 1. What changed, and why

| Issue | Proposal |
|---|---|
| Three mandatory practicals did not leave room for any one skill to be studied in depth. | One core exercise (50 min, two blocks) that dissects one skill and uses it on real data. Two optional extensions. |
| The deck now has a 15-slide block on the components of agentic use (D7–D21) and a new outcome 1, "Describe the main components of agentic use". v1 planned 12 min for the whole introduction. | Introduction 17 min (§3). |
| D2 and D32 present three exercises in sequence; D33, D34, D37 are the three exercise slides. | Change D2, D32; rewrite D33; D34 is absorbed; D33 and D37 text becomes extension slides (§5). |
| Traceability (v1: exercise 3 step 4 in the closing) is no longer something every pair has done. | The closing starts from exercise 1, part 6: every pair has written a methods sentence with all non-default parameters. |
| The exercises mixed a skill's *use* with its *quality*. Participants never looked at the skill's files. | Exercise 1 part 1 maps the files of the skill and scores it against nine criteria, with evidence. |
| Real-data check of exercise 1 (not possible in v1). | The skill and the checks were run on 1BRS (§4). Reference values are in `instructor/exercise_01_key.md`. |

## 2. Proposed timetable (120 min)

| Time | Min | Block | Who | Content | Deck |
|---|---|---|---|---|---|
| 0:00–0:03 | 3 | Welcome, start codespaces | All | Pairs form. Everyone does exercise 0 step 1 now. | D1–D3 |
| 0:03–0:20 | 17 | Introduction | Instructor | LLMs sample, verify. Components of agentic use. Guardrails. Skills and their anatomy. Pin and test. | D4–D29 (§3) |
| 0:20–0:25 | 5 | Set-up check | Pairs, helpers | Exercise 0 steps 2–4. | D30 |
| 0:25–0:33 | 8 | Live demo | Instructor | `protein-structure` on the synthetic helix; approve the command aloud; compare with `expected_quickstart.json`. | D31 |
| 0:33–0:58 | 25 | Practical 1a | Pairs | Exercise 1, parts 1–3: tour and score the skill; run it; predict, compare, careless run. | D32 (map), D33 |
| 0:58–1:03 | 5 | Plenary 1 | All | "Which component would you miss most? Which default nearly gave you a wrong number?" | D33 (bottom line) |
| 1:03–1:13 | 10 | Break | | Helpers fix stuck codespaces. | D35 (unhide) |
| 1:13–1:38 | 25 | Practical 1b | Pairs | Exercise 1, parts 4–6: read all outputs; check with a second tool and with the three crystal copies; histidine and cut-off; methods sentence. Fast pairs: extensions. | D33 |
| 1:38–1:45 | 7 | Plenary 2 | All | "Which setting would you report? Which check did not need the agent?" Then code errors vs logic errors. | D36 |
| 1:45–1:55 | 10 | Closing | All | Two or three methods sentences read out. Reproducibility checklist. Pin, verify, record. | D38, D39 |
| 1:55–2:00 | 5 | Feedback, end | All | | D40, D41 |

**Balance:** instructor input 35 min (29 %: introduction, demo, closing), hands-on 50 min
(42 %), plenaries 12 min (10 %), break 10 min (8 %), set-up and welcome 8 min (7 %),
feedback 5 min (4 %).

**Inference, not tested:** with 40 people and codespaces, expect 5–10 min lost to
environment problems in the first half. Plenary 1 and the closing can each give up
2–3 min. Do not cut the practical blocks. The 12-minute tour in part 1 has not been timed
with students; pilot it with one colleague.

**Extensions.** Pairs that finish early start exercise 2 (15–20 min), then exercise 3
(needs 20 min). Inference: few pairs, if any, will reach exercise 3 in class. Both are
fully usable at home in the same repository, and the slides for them stay hidden after D41.
Say so at the start of practical 1a.

## 3. Introduction (17 min) – what to do with D4–D29

| Deck | Slide | Min | Action |
|---|---|---|---|
| D4 | How do LLMs work? | 1 | Keep. Credit footer stays. |
| D5 | What are LLMs (not) good at? | 1 | Keep. "Our skills are niche code." |
| D6 | From chat-based coding to … | 1 | Keep. |
| D7, D9–D19 | Agents; context and instructions; tools; knowledge; loop; harness; goal | 6 | New block. Notes carry no times: this is my estimate for 12 build-up slides. D8 stays hidden. |
| D20 | Vocabulary and cooking | (incl.) | Keep. D21 (hidden quiz version) is an option for a one-minute retrieval question if time allows. |
| D22 | Guardrails | 1 | Keep. Keep image credit. |
| D23–D25 | Agent skills; components; "reusable playbook" | 2 | Keep. D25 is the key sentence. |
| D26 | How to set up a skill (folder anatomy) | 1.5 | Replace the example folder `protein-interactions/` by `pymol-structure-visualization/`, the skill of exercise 1. |
| D27 | Agents load skills progressively | 1 | Fix: speaker notes are about `AGENTS.md`, not skills; the asterisk in "5,000*" has no footnote; example path → `pymol-structure-visualization/SKILL.md`. |
| D28 | How does SKILL.md look | 1 | Fix the same notes. Show the frontmatter of `pymol-structure-visualization` (the exercise reads it in part 1b). |
| D29 | A skill is code you did not write | 2 | Keep. Last line "Exercise 3" → "Exercise 1, parts 3–6". |

Sum: 3 + 6 + 1 + 2 + 1.5 + 1 + 1 + 2 = 17.5. Trim 30 s from D7–D19.
The deck notes give times only for D4–D6, D22, D23, D29 (0:04–0:11 in v1); the new times
replace them.

## 4. Exercise 1 – what it does

File: `exercises/exercise_01.md` (participants), `instructor/exercise_01_key.md` (key).
Title: *Anatomy of a good skill: the barnase–barstar interface*. 50 min in two blocks.
Skill `pymol-structure-visualization`, data `data/pdb/1BRS.pdb` (chains A, D; B, E; C, F).
Offline: `data/synthetic/two_chain_complex.pdb`.

| Part | Min | Participants | Component or quality point | Check that is not the agent's own summary |
|---|---|---|---|---|
| 1 Tour | 12 | Map ten files; read the frontmatter; score nine criteria with evidence | Frontmatter, body, `references/`, `scripts/` (geometry and chemistry apart), `evals/`, `requirements.txt`, README, provenance | The score needs a file and section as evidence |
| 2 Run | 8 | Ask the agent; compare its command with the reference command | Quick Start, Parameters | Read the command aloud before approval |
| 3 Predict, careless run | 5 | Write expected H-bond count and distance bands from *Validation* first; then run with no chains | Validation section; defaults | 895 pairs and 449 `Ligand_contact` (water) with defaults, against 84 pairs with chains A, D |
| 4 Outputs | 7 | Match six output files to *Outputs*; multi-type, untyped, hand review of 4 salt bridges | Outputs, `Interaction_Type` vs `All_Types` | Hand review of the salt bridges |
| 5 Second tool | 10 | Biopython distance (`exercises/ex01_distance_check.py`); three crystal copies; literature | Validation, methodology §8 | Independent code; replicates; two papers |
| 6 Parameters, record | 8 | `--include-histidine`, `--max-distance 4.0`; calculate the protonated fraction; write the methods sentence | Rationale, Misuse 2 | A calculation; a diff |

**Learning outcomes (D2) covered:** 1 (components of agentic use): intro plus part 1 (skills
as a component); 2 (delegate through a pinned skill): part 2; 3 (check with a second tool and
the skill's validation rules): parts 3–5; 4 (a default changes the biology): part 6.

**Results on 1BRS (A–D, no waters), for the room:** 84 contact pairs, 21 typed; 12 hydrogen
bonds, 4 salt bridges, 2 hydrophobic, 3 π–π, 6 cation–π. Top barnase residues: His102,
Arg59, Arg83 (then Lys27, Arg87), the same in all three crystal copies. The four residues
whose Ala mutants weaken binding about 10⁴-fold (Schreiber & Fersht 1993; checked in the
PubMed abstract) are all in the top five by the skill's ranking.

**What I found while preparing (details in the key):**

- *The default is risky:* with no chains the skill gives 895 pairs, including barnase–barnase
  crystal contacts and water contacts labelled `Ligand_contact` (1BRS has no ligand).
- *The skill is good but not perfect.* Seven open points, for instance: documented paths
  (`skills/…`) differ from the repository (`.github/skills/…`); histidine "~10 %" protonated
  in `SKILL.md` against "~4 %" in the methodology (calculation: 3.8 %); a test named in the
  methodology is not shipped; the closest untyped contacts are probably backbone hydrogen
  bonds that residue-level rules cannot see (my inference).
- *A bug in our own second tool.* `src/interface_report.py` produced duplicate type labels on
  real data because the skill writes `"A; B"` and the code split on `";"`. Fixed, with a test.
  The synthetic data could not show it. Use this in the closing under *Verify*.

## 5. Slide changes

| Deck | Now | Change |
|---|---|---|
| D2 | Timeline: Exercise 1, Exercise 2, "Plenary, then Exercise 3". Notes: "one per practical". | Timeline: Set-up, Demo, **Exercise 1: anatomy of a skill and the 1BRS interface**, Plenary, Break, Closing. Optional: "Extensions: exercises 2 and 3". Notes: new times. |
| D30 | "about 20 passed, 1 xfailed" | "21 passed, 1 xfailed" (repository now has one more test). Same in `exercise_00_setup.md` (done). |
| D31 | Demo on the synthetic helix | Keep. Alternative: demo the same skill as exercise 1 on `two_chain_complex.pdb`; I did not choose it, because the helix has been checked against `expected_quickstart.json` and shows the pattern without repeating exercise 1. |
| D32 | Three skills, two structures, three checks | Title: *Today: one skill in depth, two more at home*. Left: exercise 1 (`pymol-structure-visualization`, 1BRS; check: second tool, three copies, hand review). Extensions: exercise 2 (`protein-structure`; Biopython), exercise 3 (`protein-interactions`; skill's validation rule, failing test). Bottom line (checkpoint) stays. |
| D33 | Exercise 1: parse, then check | **Replace** (text below). |
| D34 | Exercise 2: hotspots | Delete or hide: absorbed into exercise 1 parts 3–6. |
| D35 | Coffee break (hidden) | Unhide. |
| D36 | Validation and correctness | Keep for plenary 2. |
| D37 | Exercise 3 | Move after D41 as hidden *Extension 3*. Change "Pairs · 20 min" to "Extension · 20 min". |
| D38 | Reproducibility checklist (hidden) | Unhide. Last line: "Exercise 1, part 6: your methods sentence, with every non-default parameter". Notes: open with two or three read-out sentences. |
| New, hidden after D41 | Extension 2 | Take the old D33 text; title "Extension: parse a structure, then check it"; "Pairs · 15–20 min · protein-structure · exercises/exercise_02.md". |

**D33 – new text** (layout of the old D33):

- Title: *1 – Anatomy of a skill, then check it*
- Steps: Map the skill's files and score it against nine criteria · Ask the agent to run it on chains A and D of 1BRS; read the command · Predict the hydrogen-bond count from the *Validation* section; then run it the careless way · Read all six output files; review the salt bridges by hand · Check with a second tool and with the three crystal copies · Change one default; write the methods sentence
- Meta: *Pairs · 2 × 25 min · pymol-structure-visualization · exercises/exercise_01.md · Offline: data/synthetic/two_chain_complex.pdb*
- Notes: 0:33–0:58 block 1 (parts 1–3), 1:13–1:38 block 2 (parts 4–6). Check that Copilot used chains A and D. Slower pairs skip 4.5, 4.6 and 5b. Fast pairs: extensions. Plenary questions in `exercise_01.md`.

## 6. Repository changes made with this proposal

| File | Change |
|---|---|
| `exercises/exercise_01.md` | **New** exercise 1 (replaces the old exercise 1). |
| `exercises/ex01_distance_check.py` | **New**, 40 lines, Biopython only. |
| `exercises/exercise_02.md` | Old exercise 1 (`protein-structure`), renumbered, marked extension, results in `results/ex02/`. |
| `exercises/exercise_03.md` | Heading and a "For:" line only; marked extension. |
| old `exercise_02.md` (pymol, hotspots) | Not kept as a file. Its steps are in exercise 1; it remains in git history. |
| `exercises/exercise_00_setup.md` | "21 passed"; step 1 at the start of the session; synthetic fallback named for exercise 1. |
| `src/interface_report.py`, `tests/test_interface_report.py` | Bug fix and one regression test. Suite: `21 passed, 1 xfailed`. |
| `instructor/exercise_01_key.md` | **New** key with reference values and open points. |
| `README.md` | Layout comments for the exercises. |
| `data/manifest.tsv` | Not changed. 1BRS `used_in` still lists `demo`; the demo uses the synthetic helix. |
| `docs/lecture_plan.md` | Not changed. Replace its timetable and demo script after review. |
| `exercises/exercise_03.md`, `instructor/README.md` | Still describe exercise 3 as a whole-class exercise in places (header time "25 min", checklist item 3). Review. |

## 7. To check before you accept

- Run exercise 1 once in a fresh codespace (Python 3.12) with the Copilot plan your students
  use. Compare with `instructor/exercise_01_key.md`. My numbers come from Python 3.10 on the
  command line, not from the codespace, and no Copilot run was done.
- Test `visualize_contacts.pml` and `draw_contacts.pml` in PyMOL. I could not install PyMOL.
  Open points: the selection form `A:ARG59`, and an unquoted `black` in `cmd.set('label_color', black)`.
  The exercise does not depend on PyMOL.
- Check whether a `mermaid` block previews in the codespace (part 4, item 6 is optional).
- Does the agent pick chains A and D and `--exclude-hetero` from the prompt? Run it three times.
- Read the two papers before you quote more than their abstracts. I checked the claims
  used here against the PubMed abstracts only.
- D2, D26–D28, D30, D32–D34, D37, D38 need editing (§3, §5). I did not edit the deck.
- Logistics from `lecture_plan.md` (Copilot plan, codespace quota, helpers) are unchanged
  and unchecked.
- Reused-slide credits: D4, D5 ("Masoomeh Rahimpour"), D22 and D42 (johnstocker – Magnific.com).
