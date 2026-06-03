"""The agent-computer interface: the tools the agent can call.

Each tool operates on a :class:`Workspace`, returns a plain-string observation,
and fails *soft* (returns an error message instead of raising) so the agent can
read the error and recover. This is the whole surface the LLM acts through.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .config import (
    DEFAULT_TEST_CMD,
    IGNORED_DIRS,
    MAX_READ_CHARS,
    TEST_TIMEOUT_S,
)
from .workspace import Workspace


@dataclass
class ToolOutcome:
    observation: str
    tests_passed: bool | None = None  # set only by run_tests
    finished: bool = False
    summary: str = ""


class Tools:
    """Bound set of tools for one workspace."""

    def __init__(self, workspace: Workspace, test_cmd: str = DEFAULT_TEST_CMD):
        self.ws = workspace
        self.test_cmd = test_cmd

    # --- read-only ----------------------------------------------------------
    def list_files(self, path: str = ".") -> ToolOutcome:
        try:
            base = self.ws.resolve(path)
        except ValueError as e:
            return ToolOutcome(f"ERROR: {e}")
        if not base.exists():
            return ToolOutcome(f"ERROR: path not found: {path}")
        files = []
        for p in sorted(base.rglob("*")):
            if any(part in IGNORED_DIRS for part in p.relative_to(self.ws.root).parts):
                continue
            if p.is_file():
                files.append(str(p.relative_to(self.ws.root)))
        listing = "\n".join(files) if files else "(no files)"
        return ToolOutcome(f"Files under {path}:\n{listing}")

    def read_file(self, path: str, start: int | None = None, end: int | None = None) -> ToolOutcome:
        try:
            target = self.ws.resolve(path)
        except ValueError as e:
            return ToolOutcome(f"ERROR: {e}")
        if not target.is_file():
            return ToolOutcome(f"ERROR: not a file: {path}")
        lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
        s = (start - 1) if start else 0
        e = end if end else len(lines)
        s = max(0, s)
        chosen = lines[s:e]
        numbered = "\n".join(f"{s + i + 1:>4}  {ln}" for i, ln in enumerate(chosen))
        if len(numbered) > MAX_READ_CHARS:
            numbered = numbered[:MAX_READ_CHARS] + "\n... (truncated; read a line range)"
        return ToolOutcome(f"{path} (lines {s + 1}-{s + len(chosen)} of {len(lines)}):\n{numbered}")

    def search(self, pattern: str, path: str = ".") -> ToolOutcome:
        try:
            base = self.ws.resolve(path)
        except ValueError as e:
            return ToolOutcome(f"ERROR: {e}")
        try:
            rx = re.compile(pattern)
        except re.error as e:
            return ToolOutcome(f"ERROR: bad regex: {e}")
        hits = []
        targets = [base] if base.is_file() else base.rglob("*")
        for p in sorted(targets):
            if not p.is_file():
                continue
            if any(part in IGNORED_DIRS for part in p.relative_to(self.ws.root).parts):
                continue
            try:
                for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    if rx.search(line):
                        hits.append(f"{p.relative_to(self.ws.root)}:{i}: {line.strip()[:160]}")
            except Exception:
                continue
            if len(hits) >= 50:
                hits.append("... (more matches; refine the pattern)")
                break
        return ToolOutcome("Matches:\n" + ("\n".join(hits) if hits else "(none)"))

    # --- mutating -----------------------------------------------------------
    def edit_file(self, path: str, old: str, new: str) -> ToolOutcome:
        """Replace an exact, unique snippet `old` with `new`."""
        try:
            target = self.ws.resolve(path)
        except ValueError as e:
            return ToolOutcome(f"ERROR: {e}")
        if not target.is_file():
            return ToolOutcome(f"ERROR: not a file: {path}")
        content = target.read_text(encoding="utf-8", errors="ignore")
        count = content.count(old)
        if count == 0:
            return ToolOutcome("ERROR: `old` snippet not found. Read the file and copy it exactly.")
        if count > 1:
            return ToolOutcome(f"ERROR: `old` snippet is not unique ({count} matches). Add more context.")
        target.write_text(content.replace(old, new), encoding="utf-8")
        return ToolOutcome(f"Edited {path} (1 replacement).")

    def write_file(self, path: str, content: str) -> ToolOutcome:
        try:
            target = self.ws.resolve(path)
        except ValueError as e:
            return ToolOutcome(f"ERROR: {e}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return ToolOutcome(f"Wrote {path} ({len(content)} chars).")

    def run_tests(self, cmd: str | None = None) -> ToolOutcome:
        result = self.ws.run_tests(cmd or self.test_cmd, timeout=TEST_TIMEOUT_S)
        tail = result.output[-3000:]
        status = "PASSED" if result.passed else ("TIMED OUT" if result.timed_out else "FAILED")
        return ToolOutcome(f"Tests {status}.\n{tail}", tests_passed=result.passed)

    def finish(self, summary: str = "") -> ToolOutcome:
        return ToolOutcome("Finishing.", finished=True, summary=summary)

    # --- dispatch -----------------------------------------------------------
    def call(self, name: str, args: dict) -> ToolOutcome:
        handler = {
            "list_files": self.list_files,
            "read_file": self.read_file,
            "search": self.search,
            "edit_file": self.edit_file,
            "write_file": self.write_file,
            "run_tests": self.run_tests,
            "finish": self.finish,
        }.get(name)
        if handler is None:
            return ToolOutcome(f"ERROR: unknown tool '{name}'. Available: list_files, read_file, "
                               "search, edit_file, write_file, run_tests, finish.")
        try:
            return handler(**args)
        except TypeError as e:
            return ToolOutcome(f"ERROR: bad arguments for {name}: {e}")
        except Exception as e:  # noqa: BLE001 - tools must never crash the loop
            return ToolOutcome(f"ERROR: {name} failed: {e}")
