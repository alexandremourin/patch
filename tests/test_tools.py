"""Tests for the agent-computer interface tools — no key needed."""
from patch.tools import Tools


def test_list_and_read(workspace):
    t = Tools(workspace)
    out = t.list_files(".").observation
    assert "mathx/ops.py" in out
    read = t.read_file("mathx/ops.py").observation
    assert "double" in read
    assert "   1" in read  # line numbers present


def test_search(workspace):
    t = Tools(workspace)
    out = t.search("def double").observation
    assert "mathx/ops.py" in out


def test_edit_file_success_and_errors(workspace):
    t = Tools(workspace)
    # not found
    assert "not found" in t.edit_file("mathx/ops.py", "NOPE", "x").observation
    # success
    ok = t.edit_file("mathx/ops.py", "x + x + 1", "x * 2")
    assert "1 replacement" in ok.observation
    assert "x * 2" in (workspace.root / "mathx" / "ops.py").read_text()


def test_edit_file_non_unique(workspace):
    (workspace.root / "dup.py").write_text("a\na\n")
    t = Tools(workspace)
    assert "not unique" in t.edit_file("dup.py", "a", "b").observation


def test_path_escape_is_blocked(workspace):
    t = Tools(workspace)
    assert "escapes" in t.read_file("../../etc/passwd").observation


def test_run_tests_reports_status(workspace):
    t = Tools(workspace, test_cmd="python -m pytest tests/test_ops.py -q")
    assert t.run_tests().tests_passed is False
    t.edit_file("mathx/ops.py", "x + x + 1", "x * 2")
    assert t.run_tests().tests_passed is True


def test_unknown_tool(workspace):
    t = Tools(workspace)
    assert "unknown tool" in t.call("nope", {}).observation


def test_finish(workspace):
    t = Tools(workspace)
    out = t.call("finish", {"summary": "done"})
    assert out.finished and out.summary == "done"
