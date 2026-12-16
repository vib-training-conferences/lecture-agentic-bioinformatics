# Lecture plan – proposal for review (draft, 12 December 2026)

Status: proposal. `docs/lecture_plan.md`, the exercises and both `.pptx` decks are unchanged.
Slide references: **C** = `20261203_agentic-coding-with-github-copilot.pptx`,
**S** = `20261202-Claude-scholarly-tasks-3h-teamleaders.pptx`, by slide number in the deck
(hidden slides counted). **N** = new slide to be made.

## 1. What changes, and why

| Issue in the current plan | Proposal |
|---|---|
| Codespaces are created at 0:10, during the demo. People then watch a build, not the demo. | Everyone clicks *Create codespace* at 0:00; the build runs during the introduction. |
| The demo runs exercise 1 steps 1–3 on 1BRS, including the Biopython cross-check. This gives away the discovery participants are meant to make in exercise 1. | Demo on `data/synthetic/alpha_helix.pdb`, which has expected values (`data/synthetic/expected_quickstart.json`). Show the pattern (prompt → approve command → read JSON → check against an independent reference). Participants then find the 1BRS surprise themselves. |
| The demo on 1BRS has no reference numbers (instructor README, item 2). | The synthetic file does. Less live risk. |
| 10 min of introduction has no slides yet for "why we pin and test". | One new slide (N4). |
| A single 15-min debrief at the end; the lesson of exercise 1 is not used in exercise 2. | Two short plenaries between practicals, plus a closing debrief. |
| One 5-min break for 40 people. | 10 min. |
| Exercise 3 (hardest, most failure-prone) gets 25 min after a short break and ends with a traceability discussion in pairs. | Pairs do steps 1–3 (20 min). Step 4 (traceability) becomes the opening of the closing plenary, where the instructor can show one worked commit. |

## 2. Proposed timetable (120 min)

| Time | Min | Block | Who | Content | Slides |
|---|---|---|---|---|---|
| 0:00–0:03 | 3 | Welcome, start codespaces | All | Pairs form. Everyone does exercise 0 step 1 now. | N1, N2 |
| 0:03–0:15 | 12 | Introduction | Instructor | LLMs sample → verify. Agentic loop. Guardrails. Skills. Why pin and test. Today's workflow. | N3, C12, C18, C20, C116, C91, S32, N4, N5 |
| 0:15–0:20 | 5 | Set-up check | Participants, helpers | Exercise 0 steps 2–4. | N6 |
| 0:20–0:28 | 8 | Live demo | Instructor | `/skills`; one `SKILL.md` *Validation* section; run `protein-structure` on `alpha_helix.pdb`; approve the command aloud; compare with `expected_quickstart.json`. | N7 |
| 0:28–0:48 | 20 | Practical 1 | Pairs | Exercise 1 (parse, read, cross-check, rerun). | N8 |
| 0:48–0:52 | 4 | Plenary 1 | All | "What did the cross-check show, and who would have noticed from the summary alone?" Bridge to the human checkpoint. | N8 (questions) |
| 0:52–1:17 | 25 | Practical 2 | Pairs | Exercise 2 (contacts, hand review, histidine default). | N9 |
| 1:17–1:27 | 10 | Break | | Helpers fix stuck codespaces; check `plip --help`. | |
| 1:27–1:32 | 5 | Plenary 2 | All | "Which histidine setting would you report, and how would you write it in the methods?" Then: code errors vs logic errors. | C113 |
| 1:32–1:52 | 20 | Practical 3 | Pairs | Exercise 3 steps 1–3 (PLIP, implausible zero, test-first fix). | N10 |
| 1:52–2:00 | 8 | Closing debrief | All | Exercise 3 step 4 as a plenary (commit, lock file, upstream issue). Reproducibility checklist. One rule per person. | N11, N12 |

**Balance:** instructor input 23 min (19 %), hands-on 70 min (58 %), plenary 17 min (14 %),
break 10 min (8 %). Exercise 1 steps 4 and *Stretch* remain inside its 20 min; slower pairs
skip step 4.

**Inference, not tested:** with 40 people and codespaces, expect 5–10 min lost to environment
problems in the first half. The 0:00 build start and the synthetic fallbacks are the buffer.
If time runs short, cut Plenary 1 to a single show of hands, not exercise time.

## 3. Introductory slides (12 min, 9 slides)

| # | Slide | Source | Purpose | Edit needed |
|---|---|---|---|---|
| 1 | **N3** Learning outcomes and timetable | new (layout of S2) | Sets expectations | see §5 |
| 2 | **C12** How do LLMs work? (sampling) | reuse | "Likely, not true" → why we verify; non-reproducibility | none; keep credit footer |
| 3 | **C18** What LLMs are (not) good at | reuse (final build of C16–18) | Niche code and scientific correctness are weak spots: our skills are niche | none |
| 4 | **C20** Chat-based vs agentic coding | reuse | The agentic loop; user supervises | none |
| 5 | **C116** Guardrails | reuse | Approve every terminal command; devcontainer = controlled environment | none. Alternative: S25 (four control points) if the audience is group leaders |
| 6 | **C91** Agent skills | reuse | Folder anatomy, `.github/skills` | none |
| 7 | **S32** Agents load skills progressively | reuse | "Loaded on demand" in one picture | Speaker notes are pasted from another slide (AGENTS.md); replace. The asterisk in "5,000*" has no footnote. Change example path to `protein-structure/SKILL.md`. |
| 8 | **N4** Why we pin and test a skill | new | Lock file, hashes, tests | see §5 |
| 9 | **N5** Today: three skills, two structures, three checks | new | Map of the practical | see §5 |

**Considered and left out** (time): C9–C11, C13–C15 (LLM training detail), C24–C25 (chat
limitations), C49 (what Copilot sees – show live in the demo instead), C61 (Copilot/Cline/
Claude comparison), C75–C79 (context, custom instructions – show `.github/copilot-instructions.md`
live), C95–C96 (MCP), C104–C106 (multi-agent). Keep C117 (privacy) as a backup slide for the
closing if participants ask about using their own data.

## 4. Other slides in the session

| Slide | Source | Where |
|---|---|---|
| N1 Title | new | 0:00 |
| N2 Start your codespace now | new | 0:00, left on screen during introduction start |
| N6 Exercise 0 | new (layout of S12) | 0:15 |
| N7 Demo | new | 0:20 |
| N8–N10 Exercises 1–3 | new (layout of S12) | before each practical |
| C113 Validation & correctness | reuse | Plenary 2 |
| N11 Reproducibility checklist | new | closing |
| N12 Three rules and one for Monday | new (layout of S41) | closing |

## 5. Content of new slides

Text below is taken from the repository (README, exercises, lecture plan) unless marked.

**N1 – Title.** *Agentic bioinformatics: protein structure parsing and interactions.*
Subtitle: GitHub Copilot agent mode with pinned Agent Skills. Presenters, date. *(Names to fill in.)*

**N2 – Start your codespace now.**
- Repository URL + QR code. *(URL to fill in; not in the repo.)*
- Code → Codespaces → Create codespace on main.
- It takes a few minutes. Leave it building; we start talking.
- Work in pairs. One laptop drives, one reads.

**N3 – What you will leave with, and how we get there.**
Left column, "By the end you can":
- Delegate a routine structure analysis to an agent through a pinned skill.
- Check the result with a second tool and with the skill's own validation rules.
- Recognise when a default parameter changes the biology, and report it.
- Find a bug in a skill, fix it test-first, and record the change.
Right column, timeline: the timetable in §2 (times and block names only).

**N4 – Why we pin and test a skill.**
Lead: a skill is code you did not write. Treat it like a reagent: lot number, QC, protocol deviation.

| Layer | Pinned by | Checked by |
|---|---|---|
| Skills | upstream commit `a1aa507` + translation patch, SHA-256 per directory | `scripts/vendor_skills.sh`, tests |
| Python packages | `requirements.lock` | install from the lock |
| PDB data | committed files + `SHA256SUMS` | `fetch_pdb.py --verify` |
| Results | deterministic code | `pytest` |

Footer: a pinned, tested skill can still be wrong for your input (exercise 3).

**N5 – Today: three skills, two structures, three checks.** Three-column diagram:

| Exercise | Skill | Data | Check |
|---|---|---|---|
| 1 | `protein-structure` | 1BRS barnase–barstar | second parser (Biopython) |
| 2 | `pymol-structure-visualization` | 1BRS chains A–D | human checkpoint + one parameter |
| 3 | `protein-interactions` + PLIP | 1HSG HIV protease–indinavir | skill's validation rule + failing test |

Bottom line (skill guide checkpoint): review the residue pairs for each interaction type by
hand before you trust the classification.

**N6 – Exercise 0, set-up check (5 min).** Steps 2–4 of `exercise_00_setup.md`: expect
`20 passed, 1 xfailed`; `vendor_skills.sh` and `fetch_pdb.py --verify` print OK; `/skills`
lists three skills. "Stuck? Raise a hand. Synthetic files in `data/synthetic/` need no network."

**N7 – Demo.** The prompt, on screen so the room can read it:
> Use the protein-structure skill to analyse data/synthetic/alpha_helix.pdb with the built-in
> DSSP implementation. Write the results to results/demo/. Show me the command you ran.

Below it: "Watch for: which command it proposes, what you approve, what you check it against."
Teaching point to say aloud: the skill's *Validation* section calls ~100 % helix a red flag for a
folded protein; for an 8-residue ideal helix it is correct. A rule is only as good as its
match to the input (same question as exercise 1, step 2).

**N8–N10 – Exercise slides** (S12 layout): title, "Pairs · N min", data and offline fallback,
learning goal in one line, the steps as numbered headings from the exercise file, and the
plenary question at the bottom. No new content.

**N11 – Reproducibility checklist.** The six bullets from the debrief section of
`docs/lecture_plan.md` (environment, code, data, parameters, verification, agent transcript),
one row each with a tick-box.

**N12 – Three rules, and one you introduce on Monday** (S41 layout, new wording):
1. **Pin** – skills, packages and data by version and hash.
2. **Verify** – a second tool, a test, and a human look.
3. **Record** – every non-default parameter, every local change, the prompts.
Right panel: round-robin, one sentence each. *(Wording is my proposal.)*

## 6. Follow-ups once exercises may change (not done)

- `exercise_00_setup.md`: "Do this while the instructor's demo is running" → "during the introduction".
- `exercise_03.md`: header says 25 min; in this plan pairs do steps 1–3 in 20 min and step 4 is plenary.
- `data/manifest.tsv`: 1BRS `used_in` lists `demo`; the demo would use the synthetic helix.
- `data/synthetic/expected_quickstart.json`: the `note` field is in Chinese. Translate it if shown in the demo.
- `docs/lecture_plan.md`: replace the timetable and demo script with this version after review.

## 7. To check before you accept

- Run the demo prompt on `alpha_helix.pdb` once and confirm the output matches
  `expected_quickstart.json` (n_residues 8, helix 100 %, Rg 4.316 Å).
- Copy the reused slides into one deck and check the master: C uses "Light title only",
  S uses "Light basic". Both are VIB templates, but fonts and footers may differ.
- C12 and C18 carry the credit "Slides inspired by … Masoomeh Rahimpour"; keep it. C116 and
  C117 carry an image credit (johnstocker – Magnific.com); keep it.

## 8. Slide order of the new deck (for review)

Status: **Reuse** = copy unchanged; **Reuse + edit** = copy, then change as noted;
**New** = to be made (content in §5). C = Copilot deck, S = Claude scholarly deck.

| # | Time | Slide | Status | Source | Notes for review |
|---|---|---|---|---|---|
| 1 | 0:00 | Title | New | N1 | Presenter names and date to fill in |
| 2 | 0:00 | Start your codespace now | New | N2 | Repository URL and QR code to fill in |
| 3 | 0:03 | What you will leave with, and how we get there | New | N3 (layout of S2) | Timeline = §2 |
| 4 | 0:04 | How do LLMs work? (sampling) | Reuse | C12 | Keep credit footer |
| 5 | 0:05 | What are LLMs (not) good at? | Reuse | C18 | Final state of the C16–C18 build; use C18 only |
| 6 | 0:06 | Chat-based vs agentic coding | Reuse | C20 | |
| 7 | 0:07 | Guardrails | Reuse | C116 | Alternative: S25 for a group-leader audience. Keep image credit |
| 8 | 0:08 | Agent skills | Reuse | C91 | |
| 9 | 0:09 | Agents load skills progressively | Reuse + edit | S32 | Replace speaker notes; resolve "5,000*"; path → `protein-structure/SKILL.md` |
| 10 | 0:11 | Why we pin and test a skill | New | N4 | |
| 11 | 0:13 | Today: three skills, two structures, three checks | New | N5 | |
| 12 | 0:15 | Exercise 0 – set-up check | New | N6 (layout of S12) | |
| 13 | 0:20 | Demo: the synthetic helix | New | N7 | Run once beforehand (§7) |
| 14 | 0:28 | Exercise 1 – parse, then check | New | N8 (layout of S12) | Plenary 1 question at the bottom; slide stays up for 0:48 |
| 15 | 0:52 | Exercise 2 – interface hotspots and the human checkpoint | New | N9 (layout of S12) | |
| 16 | 1:17 | Coffee break | Reuse | C30 | Already says 10 min |
| 17 | 1:27 | Validation & correctness | Reuse | C113 | Plenary 2: Ex2 was a logic question, Ex3 is a code bug |
| 18 | 1:32 | Exercise 3 – when the skill is wrong | New | N10 (layout of S12) | Steps 1–3 only; step 4 in closing |
| 19 | 1:52 | Reproducibility checklist | New | N11 | Opens with Ex3 step 4 (commit, lock file, upstream issue) |
| 20 | 1:57 | Three rules, and one you introduce on Monday | New | N12 (layout of S41) | Wording "Pin / Verify / Record" is a proposal |
| 21 | 2:00 | End / contact | Reuse + edit | C145 | Replace name; or S42 for the VIB training contact |
| 22 | 2:00 | Feedback | Reuse + edit | S43 | Needs a feedback URL for this course; drop if none |

Backup slides (after the end slide, hidden):

| # | Slide | Status | Source | Use if asked about |
|---|---|---|---|---|
| B1 | Privacy & sensitive data | Reuse | C117 | Using own or patient data |
| B2 | Four control points | Reuse | S25 | Team governance of agents |
| B3 | What GitHub Copilot sees | Reuse | C49 | What enters the context |
| B4 | Custom instructions | Reuse | C79 | `.github/copilot-instructions.md` |
| B5 | Model Context Protocol | Reuse | C96 | MCP and its security risks |

Count: 22 main slides (7 reused, 3 reused with edits, 12 new) and 5 backup slides.
