# Exercise 3 – When the skill is wrong: debug it with the agent (25 min)

**Skill:** `protein-interactions` (with PLIP 3.0.1)
**Data:** `data/pdb/1HSG.pdb` (HIV protease with indinavir, ligand code MK1).
Offline fallback: `data/synthetic/plip_synthetic_report.xml`.
**Learning goal:** a pinned, documented, tested skill can still be wrong for your input.
Detect it from the skill's own validation rules, fix it with a regression test, and record
the change.

## 1. Run PLIP, then the skill (5 min)

```bash
mkdir -p results/ex03
plip -f data/pdb/1HSG.pdb -x -o results/ex03/plip
ls results/ex03/plip                      # note the name of the *_report.xml file
```

Then ask Copilot:

> Use the protein-interactions skill to analyse the PLIP XML report in results/ex03/plip/.
> Make the Mermaid graph and the PyMOL script. Output to results/ex03/skill/.
> List the top hotspot residues.

## 2. Is the answer plausible? (5 min)

Look at the number of interactions the skill reports. Then read the **Validation** section
of `.github/skills/protein-interactions/SKILL.md`. What does it say about a result of `0`
for a non-empty report?

Open the PLIP XML file. Does PLIP itself report interactions? Under which elements?

## 3. Fix it with a failing test first (10 min)

The repository already contains a test for this: `tests/test_plip_parser.py`.

```bash
python -m pytest tests/test_plip_parser.py -v
```

It is marked `xfail(strict=True)`: a known failure. Ask Copilot:

> tests/test_plip_parser.py::test_parser_reads_plip3_report is an expected failure.
> Explain why plip_parser.parse_plip_xml returns no records for a PLIP 3.0.1 report.
> Propose the smallest change to .github/skills/protein-interactions/scripts/plip_parser.py
> that makes it pass. Do not change the test's assertions.

Review the diff before you accept it. Then:

1. Remove the `xfail` marker and run `python -m pytest -q`.
2. `test_vendored_skills_match_lock` now fails. **Read why.** That failure is correct:
   you changed pinned code.
3. Rerun step 1 on 1HSG. Which protease residues does the skill rank as hotspots?
   Are the catalytic aspartates (Asp25 on each chain) among the contacts?

## 4. Make the change traceable (5 min)

Discuss and decide, as you would in your own lab:

- Commit the fix on a branch with a message that states what, why and how it was tested.
- Update `skills.lock.json` (`python scripts/hash_tree.py --print .github/skills/protein-interactions`)
  and fill in `local_modifications`.
- Draft an upstream issue for the skill's authors, with the minimal example
  (`data/synthetic/plip_synthetic_report.xml`) and your test.

Ask yourself: if you had not looked at the number, what would have gone into your figure?
