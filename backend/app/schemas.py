"""Request validation for the API (Pydantic v2)."""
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
