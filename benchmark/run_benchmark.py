"""Fix-rate benchmark for patch.

A toy repo (`toy_repo/`) ships with 8 seeded bugs, each with a test that FAILS at
the start. For every bug we:

  1. give the agent a fresh copy of the repo + the bug description,
  2. let it run, scoped to that bug's failing test,
  3. check whether that test now PASSES.

Fix rate = bugs fixed / total. Requires an LLM key (the agent calls the model):
    make benchmark

Outputs numbers + assets/benchmark.png. No network needed (tests are local).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from patch.agent import run_agent  # noqa: E402
from patch.config import ASSETS_DIR, has_llm_key  # noqa: E402
from patch.llm import USAGE, get_llm  # noqa: E402
from patch.workspace import Workspace  # noqa: E402

BENCH_DIR = Path(__file__).resolve().parent
TOY_REPO = BENCH_DIR / "toy_repo"
BUGS = BENCH_DIR / "bugs.jsonl"


def load_bugs() -> list[dict]:
    return [json.loads(l) for l in BUGS.read_text().splitlines() if l.strip()]


def _starts_red(bug: dict) -> bool:
    """Sanity check: the bug's test should fail before any fix."""
    with Workspace(TOY_REPO) as ws:
        return not ws.run_tests(f"python -m pytest {bug['test']} -q").passed


def run() -> dict:
    llm = get_llm()
    bugs = load_bugs()
    results = []

    for i, bug in enumerate(bugs, start=1):
        test_cmd = f"python -m pytest {bug['test']} -q"
        print(f"[{i}/{len(bugs)}] {bug['id']}: {bug['description'][:60]}...")
        t0 = time.perf_counter()
        with Workspace(TOY_REPO) as ws:
            red_before = not ws.run_tests(test_cmd).passed
            res = run_agent(ws, bug["description"], llm, test_cmd=test_cmd)
        elapsed = time.perf_counter() - t0
        fixed = bool(res.solved and red_before)
        results.append(
            {
                "id": bug["id"],
                "fixed": fixed,
                "steps": res.n_steps,
                "seconds": round(elapsed, 1),
                "diff_lines": len(res.diff.splitlines()),
            }
        )
        print(f"      {'FIXED' if fixed else 'not fixed'} in {res.n_steps} steps, {elapsed:.0f}s")

    n = len(bugs)
    fixed = sum(r["fixed"] for r in results)
    return {
        "n_bugs": n,
        "fixed": fixed,
        "fix_rate": round(fixed / n, 3),
        "avg_steps": round(sum(r["steps"] for r in results) / n, 1),
        "total_input_tokens": USAGE.input_tokens,
        "total_output_tokens": USAGE.output_tokens,
        "per_bug": results,
    }


def make_chart(results: dict, out_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ids = [r["id"] for r in results["per_bug"]]
    colors = ["#2f9e57" if r["fixed"] else "#c0392b" for r in results["per_bug"]]

    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(ids, [1] * len(ids), color=colors, width=0.6)
    ax.set_yticks([])
    ax.set_ylim(0, 1.3)
    ax.set_title(
        f"patch fix rate: {results['fixed']}/{results['n_bugs']} "
        f"({results['fix_rate'] * 100:.0f}%)  ·  green = fixed, red = not",
        fontsize=12,
        fontweight="bold",
    )
    plt.xticks(rotation=35, ha="right")
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=130)
    print(f"\nChart saved to {out_path}")


def main() -> None:
    if not has_llm_key():
        print(
            "No LLM key found. The fix-rate benchmark runs the agent, which needs a model.\n"
            "Add ANTHROPIC_API_KEY (or OPENAI_API_KEY) to .env, then run `make benchmark`."
        )
        sys.exit(1)

    results = run()
    print("\n== Results ==")
    print(f"  fix rate: {results['fixed']}/{results['n_bugs']} ({results['fix_rate'] * 100:.0f}%)")
    print(f"  avg steps/bug: {results['avg_steps']}")

    out_json = ASSETS_DIR / "benchmark_results.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Results written to {out_json}")
    make_chart(results, ASSETS_DIR / "benchmark.png")


if __name__ == "__main__":
    main()
