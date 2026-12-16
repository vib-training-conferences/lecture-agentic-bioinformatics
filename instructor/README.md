# Instructor notes

Not for participants. Consider removing this folder (or moving it to a private branch)
from the copy participants receive.

## Before the lecture (checklist)

1. `python scripts/fetch_pdb.py` in a codespace, inspect the two files, commit `data/pdb/`.
2. Run every exercise once end to end in a fresh codespace and note the numbers you get
   for 1BRS and 1HSG. The repository does not contain expected values for the real
   structures, because they could not be generated when the repository was built.
3. Confirm the PLIP install in the codespace: `plip --help`. Exercises 1 and 4 need it; the
   fallback for exercise 1 is the committed report in `data/plip/1BRS_AD/`.
4. Confirm that `/skills` lists the three skills with the Copilot plan your participants use.
5. Replace the devcontainer image tag by its digest (`docker inspect` or the build log).
6. Decide which barnase–barstar pair to use in 1BRS (exercises use A–D) and check it.
7. Keys with reference values: `exercise_01_key.md` (protein-interactions, core) and
   `exercise_03_key.md` (pymol skill, extension). Exercises 2 and 4 have no key yet.

## English translation of the skills

The upstream skills are in Chinese. `patches/0001-translate-skills-to-english.patch` translates
comments, docstrings, messages, output labels and the reference documents, and renames the
CSV column `Label_CN` to `Label`. Program logic is unchanged (checked token by token against
upstream, ignoring comments and strings). `bash scripts/vendor_skills.sh --update` re-creates
the translated skills from the pinned commit. The translation was machine-assisted; spot-check
the reference documents you show participants. Two upstream statements were translated as
written but look wrong: the pLDDT band "< 70 very high" in
`protein-interactions/references/methodology.md` (marked with a translator's note), and the HIS
protonation figure, given as ~10 % in `contact_chemistry.py`/`SKILL.md` but ~4 % in the
pymol-structure-visualization methodology.

## Exercise 1 and exercise 4: the PLIP parser fix

`patches/0001-plip-parser-nested-bindingsites.patch` is a minimal fix:

- iterate over every `<interactions>` element (PLIP 3.x nests one per `<bindingsite>`);
- convert item elements without an `onf` attribute with the element-style converter;
- read PLIP 3.x distance tags (`dist`, `dist_d-a`, `centdist`, `dist_a-w`).

Apply with `git apply instructor/patches/0001-plip-parser-nested-bindingsites.patch`.
`exercises/ex01_plip3.patch` is the same patch with paths relative to the skill folder
(`patch -p1 -d <copy of the skill>`). **Participants can see it**: exercise 1 applies it to a
copy so that they can go on after the "0 interactions" result; exercise 4 asks them to
derive the fix themselves and compare it with this patch. Tested on 16 December 2026
(PLIP 3.0.1, Python 3.14, not the codespace): 1 hydrogen bond on
`data/synthetic/plip_synthetic_report.xml` (3.65 Å); 35 interactions on 1BRS chains A/D
(the same counts as PLIP's own report: 8 H-bonds, 4 salt bridges, 6 hydrophobic, 1 π-stack,
16 water bridges); 27 on 1HSG (6 H-bonds, 2 salt bridges, 15 hydrophobic, 4 water bridges).
Repeat in the codespace before the lecture.

The bug was found while building this repository, against upstream commit
`a1aa5073a1197ceffab2fc7cec6cd96920f98626`. Check upstream for a fix before the lecture;
if it has been fixed, either keep the pinned commit (the exercise still works) or switch to
another exercise.
