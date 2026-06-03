"""Shared test fixtures: a tiny sample repo and a scripted LLM (no key/network)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from patch.workspace import Workspace

REPO_ROOT = Path(__file__).resolve().parent.parent
TOY_REPO = REPO_ROOT / "benchmark" / "toy_repo"


class ScriptedLLM:
    """Returns a fixed list of responses in order (each a JSON action string).

    Once the script is exhausted it keeps returning the last response, which lets
    'never finishes' scenarios run until MAX_STEPS.
    """

    def __init__(self, responses: list[str]):
        self.responses = responses
        self.i = 0
        self.calls = 0

    def complete(self, system: str, messages: list[dict]) -> str:
        self.calls += 1
        idx = min(self.i, len(self.responses) - 1)
        self.i += 1
        return self.responses[idx]


def action(tool: str, **args) -> str:
    return json.dumps({"thought": f"do {tool}", "tool": tool, "args": args})


@pytest.fixture
def sample_repo(tmp_path) -> Path:
    """A minimal repo with one buggy function and its failing test."""
    pkg = tmp_path / "mathx"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "ops.py").write_text("def double(x):\n    return x + x + 1  # bug\n")
    tests = tmp_path / "tests"
    tests.mkdir()
    (tmp_path / "conftest.py").write_text(
        "import os, sys\nsys.path.insert(0, os.path.dirname(__file__))\n"
    )
    (tests / "test_ops.py").write_text(
        "from mathx.ops import double\n\ndef test_double():\n    assert double(3) == 6\n"
    )
    return tmp_path


@pytest.fixture
def workspace(sample_repo) -> Workspace:
    ws = Workspace(sample_repo)
    yield ws
    ws.cleanup()
