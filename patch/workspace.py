"""An isolated, disposable copy of the target repo.

The agent NEVER touches the original repo. We copy it into a temp directory, make
a git baseline commit, let the agent edit the working tree, then read the patch
back as a unified diff against that baseline. Tests run inside this copy.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .config import IGNORED_DIRS, TEST_TIMEOUT_S


@dataclass
class TestResult:
    passed: bool
    output: str
    timed_out: bool = False


class Workspace:
    def __init__(self, source_repo: str | Path):
        self.source = Path(source_repo).resolve()
        if not self.source.is_dir():
            raise FileNotFoundError(f"Not a directory: {self.source}")
        # Resolve so symlinked temp dirs (e.g. /var -> /private/var on macOS)
        # compare equal to resolved child paths in the escape check.
        self.root = Path(tempfile.mkdtemp(prefix="patch_ws_")).resolve()
        self._copy_source()
        self._git_baseline()

    # --- setup ---------------------------------------------------------------
    def _copy_source(self) -> None:
        shutil.copytree(
            self.source,
            self.root,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(*IGNORED_DIRS),
        )

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )

    def _git_baseline(self) -> None:
        self._git("init", "-q")
        self._git("config", "user.email", "agent@patch.local")
        self._git("config", "user.name", "patch-agent")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "baseline", "--allow-empty")

    # --- path safety ---------------------------------------------------------
    def resolve(self, rel_path: str) -> Path:
        """Resolve a path inside the workspace, refusing anything that escapes it."""
        target = (self.root / rel_path).resolve()
        if self.root not in target.parents and target != self.root:
            raise ValueError(f"Path escapes the workspace: {rel_path}")
        return target

    # --- tests ---------------------------------------------------------------
    def run_tests(self, cmd: str, timeout: float = TEST_TIMEOUT_S) -> TestResult:
        """Run a test command inside the workspace; never raises."""
        # Use this interpreter so the workspace inherits our installed deps.
        cmd = cmd.replace("python", sys.executable, 1) if cmd.startswith("python") else cmd
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return TestResult(passed=False, output="Test run timed out.", timed_out=True)
        output = (proc.stdout or "") + (proc.stderr or "")
        return TestResult(passed=proc.returncode == 0, output=output)

    # --- diff ----------------------------------------------------------------
    def diff(self) -> str:
        """Unified diff of all changes the agent made vs. the baseline."""
        self._git("add", "-A")
        return self._git("diff", "--cached").stdout

    def changed_files(self) -> list[str]:
        self._git("add", "-A")
        out = self._git("diff", "--cached", "--name-only").stdout
        return [line for line in out.splitlines() if line.strip()]

    # --- lifecycle -----------------------------------------------------------
    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self) -> "Workspace":
        return self

    def __exit__(self, *exc) -> None:
        self.cleanup()
