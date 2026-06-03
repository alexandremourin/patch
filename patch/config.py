"""Central configuration for patch.

Bounds keep the agent loop terminating and cheap. Everything is env-overridable.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

# --- Agent loop bounds -------------------------------------------------------
# Hard cap on agent steps (one tool call per step) — guarantees termination.
MAX_STEPS = int(os.getenv("PATCH_MAX_STEPS", "20"))
# Seconds before a test run is killed (a hanging test must not hang the agent).
TEST_TIMEOUT_S = float(os.getenv("PATCH_TEST_TIMEOUT_S", "120"))
# Max characters of a tool observation fed back to the model (keeps context small).
MAX_OBSERVATION_CHARS = int(os.getenv("PATCH_MAX_OBS_CHARS", "6000"))
# Max characters returned by read_file in one call.
MAX_READ_CHARS = int(os.getenv("PATCH_MAX_READ_CHARS", "8000"))

# --- LLM ---------------------------------------------------------------------
ANTHROPIC_MODEL = os.getenv("PATCH_ANTHROPIC_MODEL", "claude-sonnet-4-6")
OPENAI_MODEL = os.getenv("PATCH_OPENAI_MODEL", "gpt-4o-mini")
LLM_TEMPERATURE = float(os.getenv("PATCH_LLM_TEMPERATURE", "0.0"))
LLM_MAX_TOKENS = int(os.getenv("PATCH_LLM_MAX_TOKENS", "2000"))

# --- Test command ------------------------------------------------------------
DEFAULT_TEST_CMD = os.getenv("PATCH_TEST_CMD", "python -m pytest -q")

# Directories the tools never descend into.
IGNORED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache",
    ".mypy_cache", "dist", "build", ".ruff_cache", ".patch",
}


def active_provider() -> str | None:
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return None


def has_llm_key() -> bool:
    return active_provider() is not None
