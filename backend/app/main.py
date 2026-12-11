"""FastAPI app: a thin layer over the pipeline. Routes are registered first, static files last."""
import json
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import DB_PATH, EVALUATION_DIR, FRONTEND_DIST, MODEL_NAME
from app.db import create_run, get_run, init_db, list_runs
from app.pipeline import execute_run
from app.samples import list_samples, load_sample, load_spec
from app.schemas import (
    EvaluationResponse,
    HealthResponse,
    RefactorAcceptedResponse,
    RefactorRequest,
    RunListResponse,
    RunResponse,
    SampleDetailResponse,
    SamplesResponse,
)

METRIC_KEYS = {"complexity": "complexity_total", "complexity_max": "complexity_max",
               "maintainability": "maintainability", "lines": "lines"}


def _iso(timestamp: str | None) -> str | None:
    """SQLite stores UTC as 'YYYY-MM-DD HH:MM:SS'; the API returns ISO 8601 with a Z."""
    return timestamp.replace(" ", "T") + "Z" if timestamp else None


def _metrics_view(stored: dict | None) -> dict | None:
    """Reshape stored {before, after} into the contract's {metric: {before, after}}, or None."""
    if not stored or not stored.get("before") or not stored.get("after"):
        return None
    return {name: {"before": stored["before"][key], "after": stored["after"][key]} for name, key in METRIC_KEYS.items()}


def _attempt_view(attempt: dict) -> dict:
    """One attempt for the API. Layer `details` stay internal (they are LLM feedback, already in `feedback`)."""
    return {
        "attempt_no": attempt["attempt_no"], "candidate_code": attempt["candidate_code"],
        "status": attempt["status"], "feedback": attempt["feedback"], "test_seconds": attempt["test_seconds"],
        "layers": [{"name": l["name"], "status": l["status"], "summary": l["summary"]} for l in attempt["layers"] or []],
    }


def _run_view(run: dict) -> dict:
    """The Run object from the API contract."""
    return {
        "id": run["id"], "sample": run["sample"], "mode": run["mode"], "model": run["model"],
        "status": run["status"], "stage": run["stage"], "verdict": run["verdict"],
        "created_at": _iso(run["created_at"]), "duration_seconds": run["duration_seconds"],
        "current_attempt": run["attempts"], "max_attempts": run["max_attempts"],
        "input_tokens": run["input_tokens"], "output_tokens": run["output_tokens"],
        "original_code": run["original_code"], "final_code": run["final_code"],
        "metrics": _metrics_view(run["metrics"]), "oracle": run["oracle"],
        "attempts": [_attempt_view(a) for a in run["attempts_list"]], "error": run["error"],
    }


def _summary_view(run: dict) -> dict:
    """One row of the run list."""
    metrics = run["metrics"] or {}
    return {
        "id": run["id"], "sample": run["sample"], "mode": run["mode"], "verdict": run["verdict"],
        "status": run["status"], "attempts": run["attempts"], "created_at": _iso(run["created_at"]),
        "duration_seconds": run["duration_seconds"],
        "complexity_before": (metrics.get("before") or {}).get("complexity_total"),
        "complexity_after": (metrics.get("after") or {}).get("complexity_total"),
    }


def create_app(db_path: Path = DB_PATH, dist_dir: Path = FRONTEND_DIST, eval_dir: Path = EVALUATION_DIR) -> FastAPI:
    """Build the app. Paths are parameters so tests can use temporary folders."""
    app = FastAPI(title="Refactor Verifier")
    init_db(db_path)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        # The contract says `detail` is always a string; FastAPI's default is a list.
        parts = [f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in error.errors()]
        return JSONResponse(status_code=422, content={"detail": "; ".join(parts)})

    @app.get("/api/health", response_model=HealthResponse)
    def health() -> dict:
        return {"status": "ok", "model": MODEL_NAME}

    @app.get("/api/samples", response_model=SamplesResponse)
    def samples() -> dict:
        return {"items": list_samples()}

    @app.get("/api/samples/{name}", response_model=SampleDetailResponse)
    def sample(name: str) -> dict:
        if name not in list_samples():  # checking against the list also blocks path tricks like ../
            raise HTTPException(status_code=404, detail=f"unknown sample: {name}")
        code, tests = load_sample(name)
        return {"name": name, "code": code, "tests": tests}

    @app.post("/api/refactor", status_code=202, response_model=RefactorAcceptedResponse)
    def refactor(request: RefactorRequest, background: BackgroundTasks) -> dict:
        if request.sample is not None and request.sample not in list_samples():
            raise HTTPException(status_code=400, detail=f"unknown sample: {request.sample}")
        spec = load_spec(request.sample) if request.sample else {}
        run_id = create_run(request.sample, request.mode, request.code, request.max_attempts, db_path)
        # A plain `def` task runs in a worker thread, so the request returns immediately.
        background.add_task(execute_run, run_id, request.code, request.tests, request.mode,
                            request.max_attempts, spec, db_path)
        return {"run_id": run_id}

    @app.get("/api/runs", response_model=RunListResponse)
    def runs(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)) -> dict:
        total, rows = list_runs(limit, offset, db_path)
        return {"total": total, "items": [_summary_view(r) for r in rows]}

    @app.get("/api/runs/{run_id}", response_model=RunResponse)
    def run(run_id: int) -> dict:
        found = get_run(run_id, db_path)
        if found is None:
            raise HTTPException(status_code=404, detail=f"run {run_id} not found")
        return _run_view(found)

    @app.get("/api/evaluation", response_model=EvaluationResponse)
    def evaluation() -> dict:
        files = sorted(eval_dir.glob("summary_*.json")) if eval_dir.exists() else []
        if not files:
            raise HTTPException(status_code=404, detail="no evaluation results yet; run evaluation/run_evaluation.py")
        return json.loads(files[-1].read_text(encoding="utf-8"))  # names sort by timestamp, so last = latest

    # Mounted last: "/" matches everything, so API routes must be registered before it.
    if dist_dir.exists():
        app.mount("/", StaticFiles(directory=dist_dir, html=True), name="frontend")
    return app


# Module-level app so `uvicorn app.main:app --reload --port 8000` works directly.
app = create_app()
