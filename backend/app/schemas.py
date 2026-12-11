"""Request and response schemas for the API (Pydantic v2), matching docs/api-contract.md."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.config import MAX_ATTEMPTS

MAX_BYTES = 20 * 1024  # code and tests may each be at most 20 KB


class RefactorRequest(BaseModel):
    """Body of POST /api/refactor."""

    code: str
    tests: str
    mode: Literal["baseline", "verify_only", "verify_retry", "full"]
    max_attempts: int = Field(default=MAX_ATTEMPTS, ge=1, le=10)  # the cap protects the LLM bill
    sample: str | None = None

    @field_validator("code", "tests")
    @classmethod
    def check_size(cls, value: str) -> str:
        """Reject empty text and anything over 20 KB (bytes, not characters)."""
        if not value.strip():
            raise ValueError("must not be empty")
        if len(value.encode("utf-8")) > MAX_BYTES:
            raise ValueError("must be under 20 KB")
        return value


class HealthResponse(BaseModel):
    """Response of GET /api/health."""

    status: str
    model: str


class SamplesResponse(BaseModel):
    """Response of GET /api/samples."""

    items: list[str]


class SampleDetailResponse(BaseModel):
    """Response of GET /api/samples/{name}."""

    name: str
    code: str
    tests: str


class RefactorAcceptedResponse(BaseModel):
    """Response of POST /api/refactor."""

    run_id: int


class MetricPair(BaseModel):
    """Before/after values for one Radon metric."""

    before: float
    after: float


class MetricsSummary(BaseModel):
    """Before/after code quality metrics for a finished run."""

    complexity: MetricPair
    complexity_max: MetricPair
    maintainability: MetricPair
    lines: MetricPair


class OracleResult(BaseModel):
    """Held-out oracle check result."""

    behavior_preserved: bool | None
    summary: str


class LayerResult(BaseModel):
    """Outcome of one verification layer on an attempt."""

    name: str
    status: Literal["passed", "failed", "skipped", "error", "timeout"]
    summary: str


class AttemptResponse(BaseModel):
    """One generate-and-verify attempt within a run."""

    attempt_no: int
    candidate_code: str
    status: Literal["passed", "failed", "timeout", "error"]
    feedback: str
    test_seconds: float
    layers: list[LayerResult]


class RunResponse(BaseModel):
    """Full Run object returned by GET /api/runs/{id}."""

    id: int
    sample: str | None
    mode: str | None
    model: str
    status: Literal["queued", "running", "finished", "error"]
    stage: Literal["generating", "verifying", "analyzing", "done"] | None
    verdict: Literal["accepted", "rejected", "unverified"] | None
    created_at: str | None
    duration_seconds: float | None
    current_attempt: int
    max_attempts: int | None
    input_tokens: int
    output_tokens: int
    original_code: str | None
    final_code: str | None
    metrics: MetricsSummary | None
    oracle: OracleResult | None
    attempts: list[AttemptResponse]
    error: str | None


class RunSummaryItem(BaseModel):
    """One row of GET /api/runs."""

    id: int
    sample: str | None
    mode: str | None
    verdict: str | None
    status: str | None
    attempts: int
    created_at: str | None
    duration_seconds: float | None
    complexity_before: float | None
    complexity_after: float | None


class RunListResponse(BaseModel):
    """Paged response of GET /api/runs."""

    total: int
    items: list[RunSummaryItem]


class EvaluationSetupSummary(BaseModel):
    """Aggregated evaluation stats for one ablation setup."""

    setup: str
    label: str
    runs: int
    behavior_preserved_rate: float
    ci_low: float
    ci_high: float
    avg_complexity_drop: float
    avg_attempts: float
    retry_fixed: int
    avg_seconds: float
    avg_input_tokens: float
    avg_output_tokens: float


class EvaluationResponse(BaseModel):
    """Response of GET /api/evaluation."""

    generated_at: str
    dataset_size: int
    setups: list[EvaluationSetupSummary]
