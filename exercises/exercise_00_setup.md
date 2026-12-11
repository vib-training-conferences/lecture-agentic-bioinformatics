# Exercise 0 – Set-up check (5 min)

Do this while the instructor's demo is running; the codespace takes a few minutes to build.

1. On the repository page, choose **Code → Codespaces → Create codespace on main**.
2. Wait for the terminal to show the test summary from the set-up script. You should see
   something like `20 passed, 1 xfailed`. The single *xfailed* test is expected; it is the
   subject of exercise 3.
3. Check the pinned skills and data:

   ```bash
   bash scripts/vendor_skills.sh        # four lines starting with OK
   python scripts/fetch_pdb.py --verify # OK for 1BRS.pdb and 1HSG.pdb
   ```

4. Open Copilot Chat, switch to **Agent** mode and type `/skills`.
   You should see `protein-structure`, `protein-interactions` and `pymol-structure-visualization`.
   If you do not, ask: *"Which agent skills are available in this repository?"*

**If something fails:** tell a helper. Exercises 1 and 2 also work with the synthetic files
in `data/synthetic/`, which need no network.
