# Instructions for GitHub Copilot in this repository

This is a teaching repository for a lecture on agentic coding in bioinformatics.
Participants are life scientists who are learning to supervise an AI agent.

## Use the skills

Three Agent Skills are in `.github/skills/`:

- `protein-structure`: PDB parsing, secondary structure, radius of gyration.
- `pymol-structure-visualization`: inter-chain residue contacts, hotspots, PyMOL scripts.
- `protein-interactions`: PLIP report parsing, interaction hotspots, Mermaid graphs.

Prefer running the skill scripts over writing new analysis code. The scripts need
`PYTHONPATH` to include `packages/`; the dev container sets this. If you run them
elsewhere, prefix the command with `PYTHONPATH=packages`.

## Rules

- Do not modify anything in `.github/skills/` or `packages/` unless the user explicitly
  asks for it. These directories are pinned in `skills.lock.json`. If you do change
  them, say so and remind the user that `scripts/vendor_skills.sh` will report a mismatch.
- Never invent numbers, residue names, citations or PDB metadata. Report what the
  output files contain. If something is not in the output, say that it is not there.
- Write results to `results/<exercise>/` and never into `data/`.
- Show the exact command you ran, so the participant can rerun it.
- When you write code, add or update a test in `tests/` and run `python -m pytest -q`.
- Use British English in prose.
- The skills have been translated from Chinese to English by a local patch
  (`patches/`). A few `--help` descriptions from `packages/bioagent_core` are still in
  Chinese; translate them for the user when they matter, without editing the package.
