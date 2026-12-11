# Known Limitations

## 1. Sandbox Isolation
- **`SubprocessRunner` (default):** Runs pytest in a temporary folder with a minimal environment allow-list (`PATH`, `SYSTEMROOT`, `TEMP`, `TMP`), `stdin=DEVNULL`, and a process timeout. **It is not a security boundary**: malicious or buggy generated code can still read files accessible to the OS user, open network connections, or allocate excessive memory.
- **`DockerRunner` (optional):** Adds `--network none`, `--memory 256m`, `--cpus 1`, `--pids-limit 128`, `--read-only`, and a read-only workspace bind mount. **It still does not protect against** container/kernel escapes or misconfigured Docker hosts, has higher startup latency per run, and has **not been executed on this machine** (Docker Desktop is not installed; only its CLI argument construction is unit-tested).

## 2. Verification & Oracle Coverage
- **Bounded Hypothesis domains:** Differential testing only generates inputs from the strategies written in each sample's `differential.py`. Edge cases outside those strategies (or samples pasted without a spec) are not covered.
- **Exception comparison is by type only:** Differential testing checks `type(error).__name__` rather than exception message strings, so reworded error messages pass.
- **Supplementary test dependency:** Layer 2 depends on the LLM writing valid pytest tests for the original code; if the LLM fails or produces invalid tests, the layer is marked `skipped` rather than failing the candidate.
- **Complexity metric scope:** `change_check` forbids total cyclomatic complexity from increasing, which can reject a refactor that splits one large function into helper functions (`def` adds 1 base complexity per function) even when readability improves.

## 3. Performance & Concurrency
- **MCP process startup overhead:** When `USE_MCP=true`, each tool call spawns a fresh stdio server subprocess (~2–3 seconds per call), making `full` mode noticeably slower than `USE_MCP=false`.
- **Single-process SQLite & BackgroundTasks:** Runs execute in FastAPI's in-process thread pool (`BackgroundTasks`). Restarting the server interrupts any in-flight run, and SQLite is meant for single-node local use rather than concurrent multi-worker scaling.

## 4. Evaluation & API Quotas
- **Partial full-sweep completion under free-tier limits:** A full `32 samples x 4 modes x 3 repeats` sweep (384 runs) exceeds Gemini Free Tier's 500 requests/day cap (`429 RESOURCE_EXHAUSTED` hit at run 310/384; runs 1–309 are checkpointed and resumable via `--resume`).
- **Python version:** Built and tested on Python 3.13.7 rather than Python 3.12 (all dependencies and tests run cleanly on 3.13).

## 5. Frontend
- **History filter limit:** Client-side verdict filtering fetches up to 200 runs (`GET /api/runs?limit=200&offset=0`, the API cap). Runs older than the newest 200 would require a server-side filter parameter.
- **Static pricing config:** Token cost estimates in the UI and evaluation harness come from `frontend/src/config/pricing.json` and may need updating if provider pricing changes.
- **Hardcoded port hint:** The offline error banner text mentions port `8000` even if FastAPI is started on another port.
