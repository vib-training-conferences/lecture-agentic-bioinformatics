# Lecture plan – 2 hours, about 40 participants

| Time | Block | Who | Content |
|---|---|---|---|
| 0:00–0:10 | Introduction | Instructor | Agentic coding vs. autocomplete. What an Agent Skill is (`SKILL.md` + scripts, loaded on demand). Why we pin and test. |
| 0:10–0:25 | Live demo | Instructor | Agent mode, `/skills`, run `protein-structure` on 1BRS, show the cross-check (exercise 1, steps 1–3). Participants start their codespaces now (exercise 0). |
| 0:25–0:30 | Set-up check | Participants | Exercise 0. Helpers fix broken environments. |
| 0:30–0:50 | Practical 1 | Pairs | Exercise 1: parse, read, cross-check, rerun. |
| 0:50–1:15 | Practical 2 | Pairs | Exercise 2: interface contacts, hand review, histidine default. |
| 1:15–1:20 | Break | | |
| 1:20–1:45 | Practical 3 | Pairs | Exercise 3: PLIP, implausible zero, test-first fix, traceability. |
| 1:45–2:00 | Debrief | All | Collect answers; reproducibility checklist below. |

## Demo script (15 min)

1. Show the repository tree, `.github/skills/` and `skills.lock.json`. Point out that the
   skills are copied from a fixed commit and hash-checked.
2. Copilot Chat → Agent mode → `/skills`. Open one `SKILL.md` and show its *Validation*
   section: the skill tells you how to check it.
3. Prompt from exercise 1, step 1. Approve the terminal command; read it aloud.
4. Open the JSON. Ask the room one question from exercise 1, step 2.
5. Run the Biopython cross-check and discuss any difference.
6. End on the skill-guide checkpoint: the pipeline output is a list for a human to review.

## Debrief: reproducibility checklist

- Environment: image tag, `requirements.lock`, Python version.
- Code: skills pinned by commit and hash; local changes recorded.
- Data: PDB files committed with SHA-256; entry version noted.
- Parameters: every non-default flag in the methods (e.g. `--include-histidine`).
- Verification: a second tool, a test, and a human look at the classification.
- Agent transcript: keep the prompts and commands with the results.

## Logistics for 40 people

- **Copilot access:** every participant needs a GitHub account with Copilot that allows
  agent mode and agent skills. Check which plan your participants have (Free, Pro,
  Education, or an organisation seat) and test with that plan before the day. Premium
  request limits on free plans can run out during the practical.
- **Codespaces:** each codespace here asks for 2 cores. Check the monthly free quota of
  the participants' accounts, or use an organisation with billing. Building 40 codespaces
  at once is slow; ask participants to create theirs at the start of the demo, or enable
  a prebuild on the repository.
- **Network:** with the PDB files committed, the practical needs network only for Copilot.
- **PyMOL:** not installed in the codespace. Participants can view `.pml` scripts in a
  local PyMOL, or use the Mol\* viewer on the RCSB entry page.
- **Helpers:** one helper per 10–12 participants worked as a rule of thumb for hands-on
  sessions; adjust to your experience.
- **Pairs:** pair programming halves the number of broken environments that block someone.
