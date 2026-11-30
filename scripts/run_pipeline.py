"""
Runs the six-agent pipeline once from the command line, without the API or a database.

    python scripts/run_pipeline.py "Write a Python function that checks if a number is prime"
    python scripts/run_pipeline.py --out result.md "Write a CSV parser"

Uses the provider from .env (LLM_PROVIDER=groq needs GROQ_API_KEY).
Set LLM_PROVIDER=fake to try it offline.
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.graph.workflow import agent_graph  # noqa: E402

SECTIONS = {
    "planner": ("plan", "Plan"),
    "research": ("research_notes", "Research Notes"),
    "coding": ("generated_code", "Generated Code"),
    "reviewer": ("review_notes", "Review Notes"),
    "tester": ("test_results", "Generated Tests"),
    "documentation": ("documentation", "Documentation"),
}


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt", help="What the agents should build")
    parser.add_argument("--out", type=Path, help="Also write the full result to this Markdown file")
    args = parser.parse_args()

    state = {
        "task_id": "cli",
        "user_prompt": args.prompt,
        "plan": "",
        "research_notes": "",
        "generated_code": "",
        "review_notes": "",
        "test_results": "",
        "test_report": "",
        "documentation": "",
        "error": "",
    }

    sections: list[str] = []
    started = time.perf_counter()
    try:
        async for update in agent_graph.astream(state, stream_mode="updates"):
            for node, output in update.items():
                field, title = SECTIONS[node]
                elapsed = time.perf_counter() - started
                print(f"\n=== {title}  ({elapsed:.1f}s) ===\n{output[field]}", flush=True)
                sections.append(f"## {title}\n\n{output[field]}")
                if output.get("test_report"):
                    print(f"\n=== Test Run ===\n{output['test_report']}", flush=True)
                    sections.append(f"## Test Run\n\n{output['test_report']}")
    except Exception as exc:  # noqa: BLE001 -- show a readable message instead of a traceback
        print(f"\nPipeline failed: {exc}", file=sys.stderr)
        return 1

    if args.out:
        args.out.write_text(f"# {args.prompt}\n\n" + "\n\n".join(sections) + "\n", encoding="utf-8")
        print(f"\nSaved to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
