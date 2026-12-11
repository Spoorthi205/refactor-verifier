# Refactor Verifier

MCP-Enabled Multi-Agent Automated Refactoring System with Behaviour Preservation Verification.

An LLM refactoring agent proposes a cleaner Python module, and an evidence-based verification pipeline checks whether behaviour is preserved using executed tests, Hypothesis differential testing, and Radon/AST complexity checks. Failing attempts return structured feedback so the agent can retry up to a limit; if all attempts fail, the original module is kept.

## Prerequisites

- Python 3.12+ (tested on Windows with Python 3.13)
- Node.js 18+ and npm
- Git Bash (Windows)
- Optional: Docker Desktop (only needed if `SANDBOX=docker`)
- An LLM API key (`GEMINI_API_KEY` for the default demo setup, or `ANTHROPIC_API_KEY` with `LLM_PROVIDER=anthropic`)

## Setup (Git Bash)

From the repository root (`refactor-verifier/`):

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r backend/requirements.txt

cp .env.example .env
# Edit .env and set your API key (never commit .env)

cd frontend
npm install
npm run build
cd ..
```

## Running the App

### Full web app (FastAPI + built React UI on port 8000)

```bash
cd /c/Users/Admin/Documents/MINIPROJECT/refactor-verifier
source .venv/Scripts/activate
cd backend
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000` (API docs at `http://localhost:8000/docs`).

### Frontend dev server (with optional mock mode)

```bash
cd /c/Users/Admin/Documents/MINIPROJECT/refactor-verifier/frontend
VITE_USE_MOCK=true npm run dev   # fake data, no backend or API key needed
# or `npm run dev` while FastAPI is running on port 8000
```

## Running Evaluation and Scripts

```bash
cd /c/Users/Admin/Documents/MINIPROJECT/refactor-verifier
source .venv/Scripts/activate

# Ablation evaluation (saves CSV, JSON, prompt logs, and summary under evaluation/results/)
python evaluation/run_evaluation.py --repeats 3
python evaluation/run_evaluation.py --repeats 1 --samples s02_dedupe s14_compress_runs
python evaluation/run_evaluation.py --resume

# Dataset & Week 1 helper scripts
cd backend
python check_dataset.py
python try_verifier.py
python coverage_all.py
python try_llm.py
python run_batch.py s01_word_count --mode full
python show_results.py
```

### Optional Docker Sandbox Build

```bash
cd /c/Users/Admin/Documents/MINIPROJECT/refactor-verifier
docker build -f docker/sandbox.Dockerfile -t refactor-verifier-sandbox .
# Then set SANDBOX=docker in .env
```

## Running Tests and Checks

```bash
# Backend suite (uses fake LLM, no API credits spent)
cd /c/Users/Admin/Documents/MINIPROJECT/refactor-verifier
source .venv/Scripts/activate
cd backend
python -m pytest -q

# Frontend checks
cd ../frontend
npm test
npm run lint
npm run build
```

## Project Layout

- `backend/app/`: FastAPI app (`main.py`, `schemas.py`), LangGraph workflow (`graph.py`), LLM client (`llm.py`), 4 verification layers (`layers.py`), Radon metrics (`metrics.py`), sandbox runners (`sandbox.py`), MCP client/gateway (`mcp_client.py`, `tool_gateway.py`), SQLite v2 storage (`db.py`), spec loader (`spec.py`, `samples.py`), and oracle (`oracle.py`).
- `backend/mcp_servers/`: FastMCP stdio servers (`test_runner_server.py`, `quality_server.py`).
- `backend/tests/`: pytest test suite.
- `data/samples/`: 32 messy Python modules (`s01`–`s32`) with `solution.py`, `test_solution.py`, `differential.py`, 15 held-out `oracle_tests.py`, and [MANIFEST.md](data/samples/MANIFEST.md).
- `evaluation/`: Resumable ablation evaluation harness (`run_evaluation.py`) and outputs under `evaluation/results/`.
- `frontend/`: React + Vite UI with Monaco Editor/DiffEditor and Recharts dashboard.
- `docs/`: [api-contract.md](docs/api-contract.md), [architecture.md](docs/architecture.md), [design-decisions.md](docs/design-decisions.md), [limitations.md](docs/limitations.md), and [demo-script.md](docs/demo-script.md).
