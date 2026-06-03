"""End-to-end agent-loop tests with a scripted LLM — no key, no network."""
from patch.agent import _parse_action, run_agent
from patch.workspace import Workspace
from tests.conftest import ScriptedLLM, action


def test_parse_action_variants():
    assert _parse_action('{"tool": "x", "args": {}}')["tool"] == "x"
    assert _parse_action('prose ```json\n{"tool":"y","args":{}}\n``` more')["tool"] == "y"
    assert _parse_action("no json here") is None


def test_agent_fixes_bug_end_to_end(workspace):
    cmd = "python -m pytest tests/test_ops.py -q"
    llm = ScriptedLLM(
        [
            action("read_file", path="mathx/ops.py"),
            action("edit_file", path="mathx/ops.py", old="x + x + 1", new="x * 2"),
            action("run_tests"),
            action("finish", summary="double should multiply by 2"),
        ]
    )
    result = run_agent(workspace, "double(3) should be 6, not 7", llm, test_cmd=cmd)
    assert result.solved is True
    assert result.stopped_reason == "finished"
    assert "x * 2" in result.diff
    assert result.summary


def test_agent_is_bounded_when_never_finishing(workspace):
    # Always reads; never edits or finishes -> must stop at max_steps, not hang.
    llm = ScriptedLLM([action("read_file", path="mathx/ops.py")])
    result = run_agent(workspace, "task", llm, test_cmd="python -m pytest -q", max_steps=4)
    assert result.n_steps == 4
    assert result.stopped_reason == "max_steps"
    assert result.solved is False


def test_agent_recovers_from_invalid_action(workspace):
    cmd = "python -m pytest tests/test_ops.py -q"
    llm = ScriptedLLM(
        [
            "this is not json",  # invalid -> agent gets an error observation
            action("edit_file", path="mathx/ops.py", old="x + x + 1", new="x * 2"),
            action("finish", summary="fixed"),
        ]
    )
    result = run_agent(workspace, "fix double", llm, test_cmd=cmd)
    assert result.solved is True
    assert result.steps[0].tool == "(invalid)"


def test_agent_handles_bad_edit_without_crashing(workspace):
    cmd = "python -m pytest tests/test_ops.py -q"
    llm = ScriptedLLM(
        [
            action("edit_file", path="mathx/ops.py", old="DOES NOT EXIST", new="x"),
            action("finish", summary="gave up"),
        ]
    )
    result = run_agent(workspace, "fix", llm, test_cmd=cmd)
    assert result.solved is False  # never actually fixed it
    assert "not found" in result.steps[0].observation
