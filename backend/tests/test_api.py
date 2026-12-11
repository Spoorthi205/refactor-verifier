import json
import time

import pytest
from fastapi.testclient import TestClient

from app import graph
from app.main import create_app
from app.schemas import (
    EvaluationResponse,
    HealthResponse,
    RefactorAcceptedResponse,
    RunListResponse,
    RunResponse,
    SampleDetailResponse,
    SamplesResponse,
)

GOOD = "def dedupe(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n    return out\n"
RUN_KEYS = {"id", "sample", "mode", "model", "status", "stage", "verdict", "created_at", "duration_seconds",
            "current_attempt", "max_attempts", "input_tokens", "output_tokens", "original_code", "final_code",
            "metrics", "oracle", "attempts", "error"}
ATTEMPT_KEYS = {"attempt_no", "candidate_code", "status", "feedback", "test_seconds", "layers"}


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "t.db", tmp_path / "no-dist", tmp_path / "results"))


@pytest.fixture
def fake_llm(monkeypatch):
    def install(candidate):
        monkeypatch.setattr(graph, "refactor", lambda o, p, f: {"candidate": candidate, "input_tokens": 3, "output_tokens": 2})
    return install


def _body(**changes):
    body = {"code": "def f():\n    return 1\n", "tests": "from solution import f\n\ndef test_f():\n    assert f() == 1\n",
            "mode": "verify_retry"}
    return {**body, **changes}


def test_health(client):
    body = HealthResponse.model_validate(client.get("/api/health").json())
    assert body.status == "ok" and body.model


def test_samples(client):
    names = SamplesResponse.model_validate(client.get("/api/samples").json()).items
    assert "s01_word_count" in names
    sample = SampleDetailResponse.model_validate(client.get(f"/api/samples/{names[0]}").json())
    assert sample.name == names[0] and sample.code and sample.tests
    assert client.get("/api/samples/nope").status_code == 404
    assert client.get("/api/samples/..%2Fconfig").status_code == 404  # path tricks are not samples


@pytest.mark.parametrize("changes", [
    {"code": ""}, {"tests": "   "}, {"mode": "turbo"}, {"max_attempts": 0}, {"max_attempts": 11},
    {"code": "x" * 20_481}, {"tests": "\u00e9" * 10_241},  # 20 KB = 20,480 bytes; each \u00e9 is 2 bytes, so the limit is in bytes
])
def test_refactor_rejects_bad_input_with_string_detail(client, changes):
    response = client.post("/api/refactor", json=_body(**changes))
    assert response.status_code == 422 and isinstance(response.json()["detail"], str)


def test_refactor_rejects_missing_fields_and_unknown_sample(client):
    response = client.post("/api/refactor", json={"code": "x"})
    assert response.status_code == 422 and "tests" in response.json()["detail"]
    assert client.post("/api/refactor", json=_body(sample="nope")).status_code == 400


def test_full_run_matches_contract(client, fake_llm):
    fake_llm(GOOD)
    original = client.get("/api/samples/s02_dedupe").json()
    response = client.post("/api/refactor", json=_body(code=original["code"], tests=original["tests"], sample="s02_dedupe"))
    assert response.status_code == 202
    run_id = RefactorAcceptedResponse.model_validate(response.json()).run_id
    for _ in range(100):  # the background task may still be running outside the test client
        run = client.get(f"/api/runs/{run_id}").json()
        if run["status"] in ("finished", "error"):
            break
        time.sleep(0.2)
    RunResponse.model_validate(run)
    assert set(run) == RUN_KEYS
    assert run["status"] == "finished" and run["stage"] == "done" and run["verdict"] == "accepted"
    assert run["created_at"].endswith("Z") and run["current_attempt"] == 1 and run["max_attempts"] == 3
    assert set(run["metrics"]) == {"complexity", "complexity_max", "maintainability", "lines"}
    assert run["metrics"]["complexity"]["after"] < run["metrics"]["complexity"]["before"]
    assert run["oracle"]["behavior_preserved"] is True
    assert set(run["attempts"][0]) == ATTEMPT_KEYS
    assert set(run["attempts"][0]["layers"][0]) == {"name", "status", "summary"}
    assert run["error"] is None


def test_failed_run_reports_error_status(client, monkeypatch):
    def boom(o, p, f):
        raise RuntimeError("llm down")
    monkeypatch.setattr(graph, "refactor", boom)
    run_id = client.post("/api/refactor", json=_body()).json()["run_id"]
    run = client.get(f"/api/runs/{run_id}").json()
    assert run["status"] == "error" and "llm down" in run["error"] and run["verdict"] is None


def test_queued_run_has_nulls_not_missing_keys(client, tmp_path):
    from app.db import create_run
    run_id = create_run(None, "full", "code", 3, tmp_path / "t.db")
    run = client.get(f"/api/runs/{run_id}").json()
    assert set(run) == RUN_KEYS
    assert run["status"] == "queued" and run["stage"] is None and run["verdict"] is None
    assert run["metrics"] is None and run["oracle"] is None and run["attempts"] == []


def test_unknown_run_is_404(client):
    response = client.get("/api/runs/999")
    assert response.status_code == 404 and isinstance(response.json()["detail"], str)


def test_run_list_pages_newest_first(client, fake_llm):
    fake_llm("def f():\n    return 1\n")
    ids = [client.post("/api/refactor", json=_body()).json()["run_id"] for _ in range(3)]
    page = client.get("/api/runs?limit=2&offset=0").json()
    RunListResponse.model_validate(page)
    assert page["total"] == 3 and [r["id"] for r in page["items"]] == [ids[2], ids[1]]
    assert set(page["items"][0]) == {"id", "sample", "mode", "verdict", "status", "attempts", "created_at",
                                     "duration_seconds", "complexity_before", "complexity_after"}
    assert client.get("/api/runs?limit=0").status_code == 422


def test_evaluation_reads_latest_summary(client, tmp_path):
    assert client.get("/api/evaluation").status_code == 404
    results = tmp_path / "results"
    results.mkdir()
    (results / "summary_20260101T000000Z.json").write_text(json.dumps({"generated_at": "old", "dataset_size": 1, "setups": []}))
    (results / "summary_20260102T000000Z.json").write_text(json.dumps({"generated_at": "new", "dataset_size": 2, "setups": []}))
    data = EvaluationResponse.model_validate(client.get("/api/evaluation").json())
    assert data.generated_at == "new" and data.dataset_size == 2


def test_frontend_is_served_after_api_routes(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>app</html>")
    client = TestClient(create_app(tmp_path / "t.db", dist, tmp_path / "results"))
    assert "app" in client.get("/").text
    assert client.get("/api/health").json()["status"] == "ok"  # the static mount did not swallow the API
