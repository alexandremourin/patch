"""patch CLI.

    patch <repo> "describe the bug or issue" [--test "python -m pytest -q"]

Shows the agent working (locate -> edit -> test -> iterate) and prints the final
diff. The original repo is never modified — the agent works on a temp copy.
"""
from __future__ import annotations

import argparse
import sys

from .agent import Step, run_agent
from .config import DEFAULT_TEST_CMD, has_llm_key
from .llm import get_llm
from .workspace import Workspace


def _on_event(step: Step) -> None:
    head = f"[{step.n}] {step.tool}"
    if step.thought:
        head += f" — {step.thought[:90]}"
    print(head, flush=True)
    first_line = step.observation.strip().splitlines()[0] if step.observation.strip() else ""
    if step.tool == "run_tests":
        print(f"     -> {first_line}", flush=True)
    elif first_line:
        print(f"     {first_line[:100]}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="patch", description="An autonomous bug-fixing agent.")
    parser.add_argument("repo", help="Path to the repository to fix.")
    parser.add_argument("task", help="Description of the bug or issue to fix.")
    parser.add_argument("--test", default=DEFAULT_TEST_CMD, help="Command used to run the tests.")
    args = parser.parse_args(argv)

    if not has_llm_key():
        print(
            "No LLM API key found. Add your key to a .env file:\n"
            "  ANTHROPIC_API_KEY=sk-ant-...   (or OPENAI_API_KEY=...)",
            file=sys.stderr,
        )
        return 1

    llm = get_llm()
    print(f"Working on a temp copy of {args.repo}\nTask: {args.task}\n")

    with Workspace(args.repo) as ws:
        result = run_agent(ws, args.task, llm, test_cmd=args.test, on_event=_on_event)

        print("\n" + "=" * 70)
        print(f"Result: {'SOLVED (tests pass)' if result.solved else 'NOT SOLVED'} "
              f"in {result.n_steps} steps ({result.stopped_reason}).")
        if result.summary:
            print(f"\nSummary:\n{result.summary}")
        print("\n--- Final diff ---")
        print(result.diff if result.diff.strip() else "(no changes)")
        print("=" * 70)

    return 0 if result.solved else 2


if __name__ == "__main__":
    raise SystemExit(main())
