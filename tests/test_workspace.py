"""Tests for the isolated workspace (copy, tests, diff) — no key needed."""
from pathlib import Path

from patch.workspace import Workspace


def test_copy_excludes_git(sample_repo):
    (sample_repo / ".git").mkdir(exist_ok=True)
    (sample_repo / ".git" / "marker").write_text("x")
    with Workspace(sample_repo) as ws:
        # The workspace has its OWN git baseline, not the source's .git marker.
        assert not (ws.root / ".git" / "marker").exists()
        assert (ws.root / "mathx" / "ops.py").exists()


def test_original_repo_is_untouched(sample_repo):
    original = (sample_repo / "mathx" / "ops.py").read_text()
    with Workspace(sample_repo) as ws:
        (ws.root / "mathx" / "ops.py").write_text("def double(x):\n    return x * 2\n")
        assert ws.diff().strip()  # workspace sees a change
    assert (sample_repo / "mathx" / "ops.py").read_text() == original  # source unchanged


def test_run_tests_red_then_green(workspace):
    cmd = "python -m pytest tests/test_ops.py -q"
    assert workspace.run_tests(cmd).passed is False
    (workspace.root / "mathx" / "ops.py").write_text("def double(x):\n    return x * 2\n")
    assert workspace.run_tests(cmd).passed is True


def test_diff_is_unified_format(workspace):
    (workspace.root / "mathx" / "ops.py").write_text("def double(x):\n    return x * 2\n")
    diff = workspace.diff()
    assert "--- a/mathx/ops.py" in diff
    assert "+    return x * 2" in diff
