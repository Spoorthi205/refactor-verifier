# Live Demo Script

This script walks through the three verification outcomes (**accepted**, **fixed by retry**, and **rejected**) plus the **History** and **Dashboard** tabs.

## Setup Before the Demo

1. Start the backend (serving the built frontend at `http://localhost:8000`):
   ```bash
   cd /c/Users/Admin/Documents/MINIPROJECT/refactor-verifier
   source .venv/Scripts/activate
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
   *(Optional: to demonstrate the deterministic 3-scenario cycle offline without spending LLM tokens, start `cd frontend && VITE_USE_MOCK=true npm run dev` and open `http://localhost:5173`. Note the yellow `Mock data` badge in the header.)*

---

## Case 1: Accepted on First Try (`s02_dedupe`, `full` mode)

1. Open the **Refactor** tab.
2. In **Sample**, select `s02_dedupe`.
3. Set **Mode** to `Full - all four layers + retry` and **Max attempts** to `3`.
4. Click **Run**.
5. **What to point out:**
   - Live polling updates the stage pills (`generating` -> `verifying` -> `analyzing` -> `done`).
   - Verdict badge turns green (`accepted`).
   - `Original (left) vs final (right)` diff shows nested index loops replaced with `for item in items: if item not in out:`.
   - **Code quality** table shows cyclomatic complexity dropping (`5 -> 3`).
   - **Independent check** shows `Behaviour preserved`.

## Case 2: Fixed by Retry (`s05_discount` or Mock Run #2)

1. *(In Mock mode, press **Run** a second time on `s02_dedupe` or view Run `#102` in **History**; in live mode, select a trap sample such as `s05_discount` or `s14_compress_runs` in `full` mode.)*
2. **What to point out in the Attempts timeline:**
   - **Attempt 1 (`failed`):** `provided_tests` passed, but `differential` (or `change_check`) caught a subtle bug (e.g., returning `0.0` float instead of `0` int) and generated exact counterexample feedback.
   - The LangGraph conditional edge (`route_after_verify`) fed that failure back into `generate_node`.
   - **Attempt 2 (`passed`):** The agent corrected the bug and passed all layers (`accepted`).

## Case 3: Correctly Rejected (`s08_sort_scores` or Mock Run #3)

1. *(In Mock mode, press **Run** a third time or open Run `#103` in **History**; in live mode, run a strict trap or inspect any `rejected` run in **History**.)*
2. **What to point out:**
   - All 3 attempts failed (including an infinite-loop `timeout` caught by the sandbox or an input-list mutation caught by differential testing).
   - Verdict badge is red (`rejected`), with the banner: *"Every attempt failed verification, so your original code was kept unchanged."*
   - Side-by-side diff shows identical original and final code (`complexity` unchanged), proving unsafe rewrites never replace working code.

---

## History & Dashboard Tour

1. Click **History**: filter by `accepted` / `rejected`, then click any run row to inspect its stored attempts, layer statuses, tokens, and estimated cost (`src/config/pricing.json`).
2. Click **Dashboard**: show the two Recharts bar charts (**Behaviour preserved rate** and **Average complexity drop**), the Wilson 95% confidence interval column, **Fixed by retry**, and click **Export CSV** to download `evaluation.csv`.
