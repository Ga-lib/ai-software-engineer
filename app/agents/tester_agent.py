"""
Tester Agent -- writes pytest unit tests for the generated code, informed by
the Reviewer Agent's notes so edge cases get covered, not just the happy path.
"""

from app.core.llm import run_llm
from app.prompts.tester_prompt import TESTER_SYSTEM_PROMPT

# Tests benefit from consistency, same reasoning as the Coding Agent.
TEMPERATURE = 0.1


async def run_tester_agent(generated_code: str, review_notes: str) -> str:
    """Returns the generated test code (including markdown fences) as plain text."""
    combined_input = (
        f"Generated code:\n{generated_code}\n\n"
        f"Review notes:\n{review_notes}"
    )
    return await run_llm("tester", TESTER_SYSTEM_PROMPT, combined_input, TEMPERATURE)
