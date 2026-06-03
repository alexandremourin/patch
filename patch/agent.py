"""The bounded agent loop: locate -> edit -> run_tests -> iterate.

The loop is deliberately small and inspectable. Each step the LLM emits one JSON
action, we execute the matching tool, and feed the observation back — until the
tests pass, the agent calls `finish`, or we hit MAX_STEPS.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable

from .config import DEFAULT_TEST_CMD, MAX_OBSERVATION_CHARS, MAX_STEPS
from .llm import LLMClient
from .prompts import system_prompt
from .tools import Tools
from .workspace import Workspace


@dataclass
class Step:
    n: int
    thought: str
    tool: str
    args: dict
    observation: str
    tests_passed: bool | None = None


@dataclass
class AgentResult:
    solved: bool
    diff: str
    summary: str
    steps: list[Step] = field(default_factory=list)
    n_steps: int = 0
    stopped_reason: str = ""


def _parse_action(text: str) -> dict | None:
    """Extract the single JSON action object from a model response."""
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start : i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def run_agent(
    workspace: Workspace,
    task: str,
    llm: LLMClient,
    test_cmd: str = DEFAULT_TEST_CMD,
    max_steps: int = MAX_STEPS,
    on_event: Callable[[Step], None] | None = None,
) -> AgentResult:
    """Run the agent on a prepared workspace and return the result + final diff."""
    tools = Tools(workspace, test_cmd=test_cmd)
    system = system_prompt(task, test_cmd)
    messages: list[dict] = [
        {"role": "user", "content": "Begin. Start by locating the relevant code."}
    ]

    steps: list[Step] = []
    last_tests_passed: bool | None = None
    summary = ""
    stopped_reason = "max_steps"

    for n in range(1, max_steps + 1):
        reply = llm.complete(system, messages)
        messages.append({"role": "assistant", "content": reply})

        action = _parse_action(reply)
        if not action or "tool" not in action:
            observation = (
                "ERROR: I could not parse an action. Respond with exactly one JSON "
                'object: {"thought": "...", "tool": "...", "args": {...}}'
            )
            step = Step(n, "", "(invalid)", {}, observation)
            steps.append(step)
            if on_event:
                on_event(step)
            messages.append({"role": "user", "content": observation})
            continue

        tool = action.get("tool", "")
        args = action.get("args", {}) or {}
        thought = action.get("thought", "")

        outcome = tools.call(tool, args)
        if outcome.tests_passed is not None:
            last_tests_passed = outcome.tests_passed

        step = Step(n, thought, tool, args, outcome.observation, outcome.tests_passed)
        steps.append(step)
        if on_event:
            on_event(step)

        if outcome.finished:
            summary = outcome.summary
            stopped_reason = "finished"
            break

        obs = outcome.observation[:MAX_OBSERVATION_CHARS]
        messages.append({"role": "user", "content": f"Observation:\n{obs}"})

    # Ground truth: run the tests one last time so `solved` reflects reality even
    # if the agent finished without a final check.
    final = tools.run_tests()
    solved = bool(final.tests_passed)

    return AgentResult(
        solved=solved,
        diff=workspace.diff(),
        summary=summary,
        steps=steps,
        n_steps=len(steps),
        stopped_reason=stopped_reason,
    )
