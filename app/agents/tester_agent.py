"""
Tester Agent -- writes pytest unit tests for the generated code, informed by
the Reviewer Agent's notes so edge cases get covered, not just the happy path.
"""

from app.core.config import get_settings
from app.core.llm import run_llm
from app.prompts.tester_prompt import TESTER_SYSTEM_PROMPT
from app.tools.test_runner import run_generated_tests

# Tests benefit from consistency, same reasoning as the Coding Agent.
TEMPERATURE = 0.1


async def run_tester_agent(generated_code: str, review_notes: str) -> str:
    """Returns the generated test code (including markdown fences) as plain text."""
    combined_input = (
        f"Generated code:\n{generated_code}\n\n"
        f"Review notes:\n{review_notes}"
    )
    return await run_llm("tester", TESTER_SYSTEM_PROMPT, combined_input, TEMPERATURE)


async def run_tests_if_enabled(generated_code: str, test_code: str) -> str:
    """Runs the generated tests when RUN_GENERATED_TESTS is on; returns a Markdown report."""
    settings = get_settings()
    if not settings.run_generated_tests:
        return "**NOT RUN**: set RUN_GENERATED_TESTS=true to run the generated tests."
    report = await run_generated_tests(generated_code, test_code, timeout=settings.test_run_timeout)
    return report.as_markdown()
