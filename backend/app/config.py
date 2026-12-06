"""Central settings. Everything else imports from here so values live in one place."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Repo root = two levels above backend/app/config.py
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")  # reads ANTHROPIC_API_KEY; never printed or logged

SAMPLES_DIR = BASE_DIR / "data" / "samples"
DB_PATH = BASE_DIR / "runs.db"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"  # output of `npm run build`
EVALUATION_DIR = BASE_DIR / "evaluation" / "results"  # written by the evaluation harness
# "gemini" for the demo; switch to "anthropic" in .env later (also set MODEL_NAME).
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "gemini")
_DEFAULT_MODELS = {"gemini": "gemini-3.5-flash-lite", "anthropic": "claude-haiku-5-5"}
MODEL_NAME = os.environ.get("MODEL_NAME", _DEFAULT_MODELS.get(LLM_PROVIDER, ""))
MAX_ATTEMPTS = 3
TEST_TIMEOUT_SECONDS = 30


# "subprocess" (default) or "docker". See docs/limitations.md for what each protects against.
SANDBOX = os.environ.get("SANDBOX", "subprocess")
DOCKER_IMAGE = os.environ.get("DOCKER_IMAGE", "refactor-verifier-sandbox")

# true = the graph's verify step calls the MCP tool servers; false = same logic called directly.
USE_MCP = os.environ.get("USE_MCP", "false").lower() == "true"
