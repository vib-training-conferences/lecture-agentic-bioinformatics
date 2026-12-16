# Exercise 0 – Set-up check (5 min)

Start step 1 at the very beginning of the session; the codespace takes a few minutes to build.

1. On the repository page, choose **Code → Codespaces → Create codespace on main**.
2. Wait for the terminal to show the test summary from the set-up script. You should see
   something like `21 passed, 1 xfailed`. The single *xfailed* test is expected; it is the
   subject of exercise 4 (an extension).
3. Check the pinned skills and data:

   ```bash
   bash scripts/vendor_skills.sh        # four lines starting with OK
   python scripts/fetch_pdb.py --verify # OK for 1BRS.pdb and 1HSG.pdb
   plip --help | head -3                # exercise 1 needs PLIP
   ```

4. Open Copilot Chat, switch to **Agent** mode and type `/skills`.
   You should see `protein-structure`, `protein-interactions` and `pymol-structure-visualization`.
   If you do not, ask: *"Which agent skills are available in this repository?"*

**If something fails:** tell a helper. Without `plip`, exercise 1 can use the committed PLIP
report (`data/plip/1BRS_AD/`, see exercise 1, part 2), which needs no network. Exercise 2 also
works with `data/synthetic/alpha_helix.pdb`.
