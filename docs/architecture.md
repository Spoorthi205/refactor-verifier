# Architecture

The browser never calls the LLM directly. All requests go through the FastAPI backend, which runs the LangGraph refactoring loop in a background thread and updates SQLite after every step so the UI can poll live progress.

```mermaid
flowchart TD
    UI["React + Vite UI (Browser)"] -->|"POST /api/refactor, GET /api/runs/{id}"| API["FastAPI Backend (backend/app/main.py)"]
    API -->|"BackgroundTasks"| PIPE["Pipeline Lifecycle (backend/app/pipeline.py)"]
    PIPE -->|"create / update / attempts"| DB[("SQLite runs.db")]
    PIPE -->|"stream steps"| GRAPH["LangGraph StateGraph (backend/app/graph.py)"]

    subgraph Workflow["LangGraph Workflow"]
        GEN["generate_node (refactor_agent.py)"] --> VER["verify_node (layers.py)"]
        VER -->|"failed and attempt < max_attempts"| GEN
        VER -->|"passed or max_attempts reached"| DONE["Final State (verdict + final_code)"]
    end

    GRAPH --> Workflow
    GEN -->|"generate()"| LLM["LLM Gateway (backend/app/llm.py)"]
    LLM -->|"Gemini or Anthropic"| EXT["External LLM API"]

    VER -->|"verify_candidate()"| GW["Tool Gateway (backend/app/tool_gateway.py)"]
    GW -->|"USE_MCP=true (langchain-mcp-adapters)"| MCP["FastMCP Stdio Servers (mcp_servers/)"]
    GW -->|"USE_MCP=false (direct)"| TOOLS["Shared Tool Logic (backend/app/tools.py)"]
    MCP --> TOOLS
    TOOLS --> SB["SandboxRunner (SubprocessRunner / DockerRunner)"]
    TOOLS --> RADON["Radon Metrics (metrics.py)"]
    SB -->|"pytest + Hypothesis"| RES["Test / Differential Results"]

    DONE --> PIPE
    PIPE -->|"final check (independent)"| ORACLE["Held-Out Oracle (oracle.py)"]
    ORACLE --> SB
```

## Module Responsibilities

1. **API & Lifecycle (`main.py`, `schemas.py`, `pipeline.py`, `db.py`):**
   - `POST /api/refactor` validates size/mode with Pydantic v2, creates a `queued` row in `runs.db`, schedules `execute_run`, and returns `202` with `run_id`.
   - `execute_run` streams graph states into `runs` and `attempts` tables so `GET /api/runs/{id}` reflects `generating`, `verifying`, `analyzing`, and `done` live.
   - `StaticFiles` is mounted at `/` after all `/api/*` routes to serve `frontend/dist`.

2. **Agent & State Graph (`graph.py`, `refactor_agent.py`, `llm.py`):**
   - `State` carries `original_code`, `tests_code`, `mode`, `spec`, `history` (combined with `operator.add`), token counters, `verdict`, and `final_code`.
   - `llm.py` is the sole LLM boundary; secrets are read from `.env` via `config.py` and never passed to candidate code.

3. **Four Verification Layers (`layers.py`):**
   - `provided_tests`: runs the sample's `test_solution.py`.
   - `supplementary_tests`: asks the LLM once per run for extra tests, keeps up to 10 that pass on the original module, and runs them on the candidate.
   - `differential`: runs Hypothesis (`derandomize=True`, `max_examples=100`) comparing return values, types, input mutations, and exception types against the original.
   - `change_check`: rejects AST-identical no-ops (ignoring comments/docstrings) and candidates whose total Radon cyclomatic complexity increased.

4. **MCP Servers & Direct Parity (`mcp_servers/`, `mcp_client.py`, `tool_gateway.py`):**
   - `test_runner_server.py` exposes `run_tests` and `run_differential`.
   - `quality_server.py` exposes `analyze_code`.
   - Both paths call the same `tools.py` functions; `USE_MCP` toggles transport without changing results.

5. **Independent Oracle & Evaluation (`oracle.py`, `evaluation/run_evaluation.py`):**
   - Runs held-out `oracle_tests.py` (when present) and a 300-example Hypothesis run with a separate seed (`987654`) on `final_code` for every mode.
