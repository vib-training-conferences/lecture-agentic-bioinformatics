# Exercise 3 (extension) – instructor key

Not for participants. Companion to `exercises/exercise_03.md`.

**How the numbers were obtained.** The skill commands in the exercise were run on
16 December 2026 on `data/pdb/1BRS.pdb` (SHA-256 `0076aae5…8f6c`, matches `SHA256SUMS`),
pinned skill commit `a1aa507` with the translation patch, Python 3.10 outside the dev
container. The code is deterministic and has no random numbers, so the dev container
(Python 3.12) should give the same values. **Run the exercise once in a fresh codespace
and compare before the lecture.** Biopython 1.89, pandas 2.3.3.

## Reference values (chains A and D, `--exclude-hetero`)

| Quantity | Value |
|---|---|
| Atoms read, residues, chains (whole file) | 5151, 1101, 6 |
| Contact pairs (≤ 6.0 Å) | 84 |
| Typed / untyped pairs | 21 / 63 |
| `by_type` | Hydrogen_bond 12, Salt_bridge 4, Hydrophobic 2, Pi_Pi 3, Cation_Pi 6, Ligand_contact 0 |
| Sum of `by_type` | 27 (> 21 because a pair can carry several types) |
| Salt bridges (distance, Å) | ARG83–ASP39 2.497; ARG59–ASP35 2.877; ARG87–ASP39 2.926; ARG59–GLU76 2.965 |
| Skill hotspots, barnase (`hotspot_a`, typed contacts) | HIS102 4, ARG59 3, ARG83 3, LYS27 2, ARG87 2 |
| Skill hotspots, barstar (`hotspot_b`) | TRP44 5, TYR29 4, ASP39 4, ASN33 2, TRP38 2 |
| `src.interface_report hotspots` (all contacts) | A:HIS102 11, D:ASP35 11 (1 typed), D:ASP39 8, D:TYR29 8, D:TRP44 7, A:ARG59 7, A:ARG83 7 |

Two hotspot definitions exist: the skill counts **typed** contacts, `interface_report`
counts **all** contacts. D:ASP35 is second by all contacts but has one typed contact.
Say so when participants compare tables.

## Part by part

**Part 1 (compare with `protein-interactions`).** Suggested answers.

- Extra files here: `README.md`, `scripts/contact_geometry.py` and `scripts/contact_chemistry.py`
  (geometry and chemistry are separate modules: the part that is physics, a distance, and the
  part that is chemistry, rules, can be changed and tested separately). `protein-interactions`
  has `plip_parser.py`, `interaction_network.py` and `alphafold_models.py` instead.
- The section *Not applicable* (in *When to Use This Skill*) points to `protein-interactions`
  (PLIP), `protein-docking-*` and `protein-structure`. In `protein-interactions` the same
  guidance is only in `evals/evals.json` (eval 4).
- Criterion 1 (*Trigger*): 2 here, 1 for `protein-interactions`. Criterion 7 (*Honesty*): 2 here
  (*Note*, methodology §8 with five limits, troubleshooting with four misuses); 1 for
  `protein-interactions`. These are my readings, not the only right ones.
- Eval 4 of `protein-interactions` routes "two-chain complex, no PLIP report" to this skill.
  In exercise 1 the pair did the opposite, on purpose: PLIP 3 can analyse a protein–protein
  interface. Both routes are valid; the difference is *which method decides what an interaction is*
  (PLIP: atom level with added hydrogens; this skill: residue chemistry, no angles).

## Part 2

Expected command as in the exercise. Typical agent deviations: omits `--exclude-hetero`
(then 282 pairs, 140 of them `Ligand_contact` = water); uses `--chains A B` (barnase–barnase);
adds `--max-distance`. The pairing check is in part 3: A touches only D (and B, C).

## Part 3 (careless run, no `--chains`, no `--exclude-hetero`)

895 pairs, 515 typed; Hydrogen_bond 36, Salt_bridge 14, Hydrophobic 7, Pi_Pi 9,
Cation_Pi 18, **Ligand_contact 449**. `per_chain_pair`: A-B 91, A-C 63, A-D 282, B-C 1,
B-E 289, C-F 169; the other nine of the 15 pairs have 0. Among those, A-E, A-F, B-D, B-F,
C-D and C-E are zero, which confirms the pairing A–D, B–E, C–F.

- A-B, A-C, B-C are barnase–barnase contacts between copies in the crystal (an inference
  from the chain pairs; check in the structure if asked).
- 1BRS has no ligand. All 513 `HETATM` records are water (HOH: A 145, B 137, C 50, D 77,
  E 64, F 40). The skill tags every protein–water contact `Ligand_contact`. The name is
  misleading here; it is a teaching moment, not a reason to distrust the other counts
  (the protein–protein counts are identical with and without `--exclude-hetero`).
- The default is permissive on purpose. The skill's workflow step 1 says to choose
  chains; the agent should have asked or chosen.

## Part 4

1. 84 pairs, 63 untyped. Untyped = no residue-chemistry rule matched; a distance-only contact.
2. 27 > 21 because `All_Types` lists several types; `Interaction_Type` has the highest
   priority only. Columns: `Interaction_Type` and `All_Types`.
3. All four are ARG against ASP or GLU. Distances 2.50–2.97 Å. The first (2.497) is just
   below the 2.6 Å band: a reason to look, not to reject (it is the minimum over all atom
   pairs of the two residues; ARG83 NH2 – ASP39 OD1). `Interaction_Type` is
   `Hydrogen_bond` because it outranks `Salt_bridge` in the skill's priority order.
4. Closest untyped (< 3.5 Å): GLU60–LEU34 2.836; HIS102–GLY31 3.035; ARG83–GLY43 3.066;
   GLN104–GLY31 3.260; HIS102–ALA36 3.363; GLU60–ASP35 3.375; ALA37–GLY43 3.424.
   The first three involve a backbone atom of the barstar residue (OE2–N, ND1–N, NH1–O).
   **My inference:** these are probably hydrogen bonds that a residue-level table cannot
   see, because the table has no entry for backbone amide N or carbonyl O of LEU or GLY.
   Distance alone does not prove it; there are no hydrogens and no angles in the file.
   PLIP (exercise 1) works at atom level.
5. In `visualize_contacts.pml` the `cmd.load(…)` line is commented out. **Not tested:**
   PyMOL was not available when this was prepared. Two things to test in PyMOL before
   telling participants the scripts run unchanged: (a) the selections are written
   `A:ARG59`; I do not know whether PyMOL accepts that form; (b) `cmd.set('label_color', black)`
   has `black` unquoted, which is a Python name, not a string.
6. Optional. Not tested in the codespace.

## Part 5

a) 2.497 Å, `NH2 – OD1`, matches. GLU60 OE2 – LEU34 N 2.836 Å.
An independent brute-force check (all standard residue pairs A–D, minimum atom distance
≤ 6.0 Å, Biopython) gave the same 84 pairs; largest difference 0.0005 Å (rounding).
`references/methodology.md` §4.4 says a test called `test_grid_matches_brute_force`
shows the same for the grid index; **that test is not in this repository or in the skill
folder**, so the claim cannot be re-run from here.

b) Replicates (all `--exclude-hetero`):

| Pair | Pairs | Typed | H-bond | Salt | Hydrophobic | Pi-Pi | Cation-Pi |
|---|---|---|---|---|---|---|---|
| A–D | 84 | 21 | 12 | 4 | 2 | 3 | 6 |
| B–E | 81 | 22 | 13 | 4 | 2 | 3 | 6 |
| C–F | 81 | 20 | 11 | 4 | 2 | 3 | 6 |

Skill hotspots on barnase are identical in all three: HIS102 4, ARG59 3, ARG83 3,
LYS27 2, ARG87 2. Of 23 typed residue pairs seen in any copy, 19 occur in all three.
Differences are in borderline contacts (SER38–TRP44 only in A–D; SER38–GLU46 only in B–E;
ASN84–TYR29 not in C–F; SER85–TYR29 not in A–D). Expected for independent copies at
2.0 Å; not a sign of a bug.

c) Skill: 12 / 13 / 11 hydrogen bonds; Buckle et al. report 14. The numbers are not
comparable: the paper uses atom-level criteria; the skill uses residue chemistry and no
angles, and misses backbone partners (item 4 above). With the three backbone-like untyped
contacts one would reach about 15. That is an inference, not a result.
Hotspots: by skill ranking all four residues (HIS102, ARG59, ARG83 in the top three on
barnase; LYS27 and ARG87 tied at 2) are in the top five. By all-contact ranking
LYS27 has 4 contacts and ranks about 16th; ARG87 is lower. Contact count is not ΔΔG
(methodology §8, item 5).
Checked on PubMed (PMIDs 8494892, 8043575): the abstract of Schreiber & Fersht 1993
states that Ala mutants of Lys27, Arg59, Arg87 and His102 raise Ki by about 10⁴; the abstract
of Buckle et al. 1994 states 14 hydrogen bonds between barnase and barstar and names the
His102 hydrogen bonds with Asp39 and Gly31. Read the papers themselves before you
quote more than the abstracts.

## Part 6

`--include-histidine`: three rows change, all HIS102 –
ASP39 gains `Salt_bridge`; TYR29 and TYR30 each gain `Cation_Pi`. Totals: Salt_bridge 4→5,
Cation_Pi 6→8. Contacts and hotspot ranks do not change.
His102 matters for binding: Schreiber & Fersht attribute the pH dependence of binding to it
(abstract, PMID 8494892).

`--max-distance 4.0`: pairs 84→36, typed 21→19. Hydrogen_bond (12), Salt_bridge (4),
Hydrophobic (2) and Pi_Pi (3) are unchanged because every pair of those types already has
a minimum atom distance below 4.0 Å. Cation_Pi falls 6→4: its type threshold is 6.0 Å, and
ARG87–TYR29 (4.313 Å) and LYS39–TRP44 (5.872 Å) lie beyond the new cut-off. The point:
`--max-distance` only removes pairs; it does not change a type's own threshold
(troubleshooting, *Misuse 2*). Methodology §2: keep it at 6.0 or above.
Protonated fraction at pH 7.4, pKa 6.0: 1/(1 + 10^1.4) = 3.8 %. `SKILL.md` and
`contact_chemistry.py` say "~10 %"; `methodology.md` says "~4 %". The calculation
supports ~4 %. (Already noted in `instructor/README.md`.)

## Known defects and open points in the skill (found while preparing)

Use these as a "find the flaw" bonus; do not present the skill as perfect.

1. Paths in *Quick Start* and the README (`skills/…`) differ from this repository
   (`.github/skills/…`).
2. Histidine protonation: ~10 % (SKILL.md, code comments) vs ~4 % (methodology) vs 3.8 %
   (calculated).
3. `references/methodology.md` cites a test file that is not shipped.
4. Protein–water contacts are tagged `Ligand_contact`.
5. Backbone hydrogen bonds to residues without a donor/acceptor entry are untyped.
6. The `.pml` selection syntax and the unquoted `black` are untested (see part 4, item 5).
7. The `--chains` row reads "Exactly 2 pairs".

## Bug found in this repository while preparing (fixed)

`src/interface_report.py` split `All_Types` on `;` without stripping the space the skill
writes after it. On 1BRS the `types` column showed duplicates such as
`Cation_Pi;Cation_Pi;Hydrogen_bond;Pi_Pi`. Fixed, with a regression test; the suite is now
`21 passed, 1 xfailed`. The synthetic data have no multi-type pair, so the old tests could
not see it. This is a good example for the closing: the second tool had a bug that only
real data revealed.

## Timing and fallbacks

- About 40 min if all parts are done: part 1 5, run 8, predict and careless run 5, outputs 7,
  checks 10, parameters and methods sentence 8 (the 5d comparison with PLIP adds 3–5 min).
  Slow pairs skip 4.5, 4.6 and 5b (replicates).
- Offline or broken codespace: run the same commands on
  `data/synthetic/two_chain_complex.pdb` (`--chains A B`). Expected: 6 contact pairs,
  3 typed (salt bridge, hydrophobic, π–π); see `data/synthetic/expected_quickstart.json`.
  The 1BRS-specific questions (barnase, replicates, literature) do not apply.

## Part 5d – comparison with PLIP (exercise 1, A–D)

| | `pymol-structure-visualization` | PLIP via `protein-interactions` | Paper |
|---|---|---|---|
| Hydrogen bonds | 12 | 8 | 14 |
| Salt bridges | ARG83–ASP39, ARG59–ASP35, ARG87–ASP39, ARG59–GLU76 | ARG83–ASP39, ARG87–ASP39, ARG59–GLU76, HIS102–ASP39 | |
| Top barnase residues | HIS102 4, ARG59 3, ARG83 3 (typed contacts) | HIS102 5, ARG59 4, TYR103 4, ARG83 3, ARG87 3 | |

Only the skill here finds ARG59–ASP35 as a salt bridge (its typed type is `Hydrogen_bond`
because that has priority; `All_Types` shows both). Only PLIP finds HIS102–ASP39 as a salt
bridge: PLIP counts histidine as charged; the skill needs `--include-histidine` (which adds
exactly that salt bridge, part 6). For a manuscript hydrogen-bond table the PLIP-based
route is the one the skills' own evals recommend (`protein-interactions` eval 3).
