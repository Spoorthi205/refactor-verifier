# API contract

The frontend is built against this contract. Later changes may only **add** fields.
JSON uses `snake_case`. Errors use HTTP 4xx/5xx with a body `{"detail": "<string>"}`.

Start the server (from `backend/`): `uvicorn app.main:create_app --factory --port 8000`

## `GET /api/health`
`200` returns `{"status": "ok", "model": "gemini-3.5-flash-lite"}`

## `GET /api/samples`
`200` returns `{"items": ["s01_word_count", "..."]}`

## `GET /api/samples/{name}`
`200` returns `{"name": "...", "code": "...", "tests": "..."}` - `404` if the name is unknown.

## `POST /api/refactor`
Body:

| field | type | notes |
|---|---|---|
| `code` | string | required, not blank, under 20 KB |
| `tests` | string | required, not blank, under 20 KB |
| `mode` | string | `baseline`, `verify_only`, `verify_retry` or `full` |
| `max_attempts` | integer | optional, default 3, 1 to 10 |
| `sample` | string | optional sample name; enables that sample's differential spec and oracle |

`202` returns `{"run_id": 7}`. The run executes in a background task; poll `GET /api/runs/{id}`.
`422` for invalid input, `400` for an unknown `sample`.

## `GET /api/runs/{id}`
`200` returns the **Run** object. `404` if the id does not exist.

```json
{
  "id": 7, "sample": "s02_dedupe", "mode": "full", "model": "gemini-3.5-flash-lite",
  "status": "finished",
  "stage": "done",
  "verdict": "accepted",
  "created_at": "2026-12-07T10:15:30Z", "duration_seconds": 41.2,
  "current_attempt": 2, "max_attempts": 3,
  "input_tokens": 1200, "output_tokens": 900,
  "original_code": "...", "final_code": "...",
  "metrics": {
    "complexity":      {"before": 8,    "after": 5},
    "complexity_max":  {"before": 8,    "after": 5},
    "maintainability": {"before": 60.1, "after": 78.4},
    "lines":           {"before": 18,   "after": 9}
  },
  "oracle": {"behavior_preserved": true, "summary": "differential: passed"},
  "attempts": [
    {"attempt_no": 1, "candidate_code": "...", "status": "failed", "feedback": "...", "test_seconds": 1.9,
     "layers": [{"name": "provided_tests", "status": "passed", "summary": "4 tests passed"}]}
  ],
  "error": null
}
```

Value sets and when a field is `null`:

| field | values |
|---|---|
| `status` | `queued`, `running`, `finished`, `error` |
| `stage` | `generating`, `verifying`, `analyzing`, `done`; `null` while `queued` |
| `verdict` | `accepted`, `rejected`, `unverified`; `null` until the run finishes |
| `metrics` | `null` until finished, or if the final code cannot be analysed (e.g. a syntax error) |
| `oracle` | `null` until finished. `behavior_preserved` is `true`/`false`, or `null` when the sample has no oracle check (for example a pasted snippet) |
| `final_code` | `null` until finished (the original code if `rejected`) |
| attempt `status` | `passed`, `failed`, `timeout`, `error` |
| layer `status` | `passed`, `failed`, `skipped`, `error`, `timeout` |
| `error` | a string if `status` is `error`, otherwise `null` |

## `GET /api/runs?limit=50&offset=0`
`limit` 1 to 200 (default 50), `offset` 0 or more. Newest first.

`200` ?
```json
{"total": 12, "items": [
  {"id": 7, "sample": "s02_dedupe", "mode": "full", "verdict": "accepted", "status": "finished",
   "attempts": 2, "created_at": "2026-12-07T10:15:30Z", "duration_seconds": 41.2,
   "complexity_before": 8, "complexity_after": 5}
]}
```
`complexity_*` are `null` until the run is finished.

## `GET /api/evaluation`
Reads the latest `evaluation/results/summary_*.json` written by the evaluation harness.
`404` if no evaluation has been run yet.

```json
{"generated_at": "2026-12-07T12:00:00Z", "dataset_size": 30, "setups": [
  {"setup": "full", "label": "Full verification", "runs": 90,
   "behavior_preserved_rate": 0.97, "ci_low": 0.91, "ci_high": 0.99,
   "avg_complexity_drop": 3.1, "avg_attempts": 1.4, "retry_fixed": 6,
   "avg_seconds": 38.0, "avg_input_tokens": 1500, "avg_output_tokens": 800}
]}
```
`ci_low`/`ci_high` are a Wilson 95% interval. `retry_fixed` counts runs that failed on attempt 1 and were accepted later.

## Static frontend
Anything not under `/api` is served from `frontend/dist` (after `npm run build`), mounted last so it never hides an API route.
