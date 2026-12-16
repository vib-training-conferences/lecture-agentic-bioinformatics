# Agentic bioinformatics: protein structure parsing and interactions

## Pre-course steps

How to: test a codespace from your own GitHub account

Goal: before the lecture, confirm that you (on a personal GitHub account) can open the repository and build the environment. 

1. Make a personal copy

* Open github.com/vib-training-conferences/lecture-agentic-bioinformatics.
* Click `Use this template` → `Create a new repository`.
* Under Owner, pick your personal account.
* Keep the name, choose `Public` or `Private`, and click `Create repository`.

2. Create the codespace

* In your copy repository , click `Code` (green button) → `Codespaces` → `⋯` → `New with options`.
* Set **Branch** to `main` and **Machine type** to `2-core`.
* Click `Create codespace`

3. Watch the build
VS Code opens in the browser and shows the build in the terminal. For the full log, open the Command Palette (Cmd/Ctrl+Shift+P) and run `Codespaces: View Creation Log`.
Wait for the postCreateCommand to finish. The estimated time is 4 minutes. The last lines should be the four OK lines from the skill check, followed by 20 passed, 1 xfailed.

## Introduction

Teaching repository for a two-hour lecture with demo and practicals (about 40 participants).
Participants use **GitHub Copilot in agent mode** with three pinned **Agent Skills** to parse
protein structures, find interface hotspots and analyse protein–ligand interactions, and
learn to check what the agent produces.

The workflow follows *Protein structure parsing and interactions* from the
[BioinfoAgent Skills guides](https://ssinder.github.io/bioinformatics-agent-skills/skill-guides/):

1. `protein-structure` – parse the PDB, assign secondary structure, compute Rg and shape.
2. `protein-interactions` – extract residue-level interactions from PLIP XML, rank hotspots.
3. `pymol-structure-visualization` – inter-chain contact geometry and PyMOL scripts.

**Checkpoint (from the guide):** review the residue pairs listed for each interaction type
by hand before you trust the classification.

## Quick start

Open in a codespace (**Code → Codespaces → Create codespace on main**). The dev container
installs the pinned environment, checks the vendored skills and runs the tests.
Then start with [`exercises/exercise_00_setup.md`](exercises/exercise_00_setup.md).

Local alternative (Python 3.12):

```bash
python -m venv .venv && source .venv/bin/activate
make setup && make verify && make test
export PYTHONPATH=$PWD/packages   # needed by the skill scripts
```

## Repository layout

```
lecture-agentic-bioinformatics/
├── .devcontainer/devcontainer.json   # pinned image, PYTHONPATH, post-create checks
├── .github/
│   ├── copilot-instructions.md       # rules for Copilot in this repo
│   └── skills/                       # vendored Agent Skills (read by Copilot)
│       ├── protein-structure/
│       ├── protein-interactions/
│       └── pymol-structure-visualization/
├── packages/bioagent_core/           # helper package the skill scripts import
├── patches/                          # local changes to the upstream skills (English translation)
├── data/
│   ├── manifest.tsv                  # PDB entries used (1BRS, 1HSG)
│   ├── pdb/                          # fetched once, committed with SHA256SUMS
│   └── synthetic/                    # offline inputs and expected values
├── exercises/
│   ├── exercise_00_setup.md          # 5 min
│   ├── exercise_01.md                # core: anatomy of protein-interactions, 1BRS (PLIP)
│   ├── ex01_distance_check.py        # independent Biopython distance (exercises 1 and 3)
│   ├── ex01_plip3.patch              # hot-fix applied to a copy of the skill in exercise 1
│   ├── exercise_02.md                # core: structure parsing + cross-check
│   ├── exercise_03.md                # extension: pymol skill, contacts, hotspots, vs PLIP
│   └── exercise_04.md                # extension: debug the PLIP parser test-first
├── src/interface_report.py           # hotspot ranking, figure, Biopython cross-check
├── tests/                            # reproduction of upstream values, unit tests
├── scripts/                          # vendoring, hashing, PDB download, synthetic data
├── docs/lecture_plan.md              # timetable, demo script, logistics
├── instructor/                       # checklist, keys, exercise-4 solution patch
├── skills.lock.json                  # upstream commit + hashes of vendored code
├── requirements.txt                  # direct dependencies, pinned
├── requirements.lock                 # full transitive lock (Python 3.12, Linux x86_64)
├── requirements-plip.txt             # optional PLIP stack (install with --no-deps)
└── Makefile
```

## Reproducibility

| Layer | How it is pinned | How it is checked |
|---|---|---|
| Base image | `python:1-3.12-bookworm` tag (replace by digest before teaching) | dev-container build |
| Python packages | `requirements.lock` (uv, Python 3.12, x86_64) | `pip install -r requirements.lock` |
| Skills | upstream commit `a1aa507` + `patches/*.patch` (English translation), SHA-256 per directory | `bash scripts/vendor_skills.sh`, test suite |
| PDB data | committed files + `data/pdb/SHA256SUMS` | `python scripts/fetch_pdb.py --verify` |
| Results | deterministic code, no random numbers; byte-stable figure | `python -m pytest -q` |

The skills ship their own validation rules (see each `SKILL.md`); the exercises use them.
`PYTHONHASHSEED=0` is set in the container. None of the code used here draws random
numbers, so no further seeds are needed; add them if you extend the exercises.

### Known issue used for teaching

At the pinned commit, the `protein-interactions` PLIP parser returns zero interactions for
PLIP 3.0.1 reports, because it does not descend into `<bindingsite>` elements. This is
captured by an expected-failure test (`tests/test_plip_parser.py`) and is seen in exercise 1 (on 1BRS) and
fixed in exercise 4. A fix is in `instructor/patches/` and `exercises/ex01_plip3.patch`.

### Other things to know

- The upstream skills are written in Chinese. This repository applies an English translation
  (`patches/0001-translate-skills-to-english.patch`, recorded in `skills.lock.json`). It changes
  text only, plus one CSV column name (`Label_CN` → `Label` in `contact_summary.csv`). The
  shared helper package `packages/bioagent_core` is untranslated; its five common `--help`
  options (`--config`, `--log-file`, `-v`, `-q`, `--version`) still show Chinese descriptions.
- PLIP is installed with `--no-deps` (see `requirements-plip.txt` for why).
- PyMOL is not in the container. The `.pml` scripts run in any local PyMOL installation.

## Licence

The vendored skills and `packages/bioagent_core` are © 2026 sinder, MIT licence
(`LICENSE-bioinformatics-agent-skills` in each directory). The PDB entries come from the
wwPDB. Choose and add a licence for the lecture material itself (for example CC BY 4.0
for text and MIT for code) before publishing.

## Acknowledgements

- The Agent Skills `protein-structure`, `protein-interactions` and
  `pymol-structure-visualization`, the `bioagent_core` helper package, the synthetic
  quickstart structures and their expected values come from
  **BioinfoAgent Skills: Agent Skills for Computational Biology** by sinder
  (<https://github.com/ssinder/bioinformatics-agent-skills>, MIT licence, release 1.0.0;
  vendored from commit `a1aa5073a1197ceffab2fc7cec6cd96920f98626`). The workflow and the
  checkpoint are taken from its
  [skill guides](https://ssinder.github.io/bioinformatics-agent-skills/skill-guides/).
  Please cite it as described in its `CITATION.cff`.
- **PLIP**: Schake P., Bolz S.N. et al. (2025) PLIP 2025: introducing protein–protein
  interactions to the protein–ligand interaction profiler. *Nucleic Acids Res.*
  doi:10.1093/nar/gkaf361 (citation as printed by PLIP 3.0.1).
- **Biopython**, **pandas**, **matplotlib**, **pytest** and **Open Babel**.
- Structures from the **RCSB Protein Data Bank / wwPDB**: 1BRS (Buckle, Schreiber &
  Fersht, 1994, *Biochemistry* 33:8878–8889, doi:10.1021/bi00196a004) and 1HSG
  (Chen et al., 1994, *J. Biol. Chem.* 269:26344–26348).
- Mutagenesis data for the barnase–barstar discussion: Schreiber & Fersht (1993)
  *Biochemistry* 32:5145–5150, doi:10.1021/bi00070a025; Schreiber & Fersht (1995)
  *J. Mol. Biol.* 248:478–486, doi:10.1016/s0022-2836(95)80064-6.
- The repository layout follows the *agentic-coding-workshop* template structure
  (dev container, data, exercises, src, tests).
- Parts of this repository were drafted with the help of an AI assistant (Claude,
  Anthropic) and reviewed by the author, who is responsible for its content.
