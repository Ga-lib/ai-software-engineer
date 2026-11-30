"""
Reviewer Agent -- critically reviews the Coding Agent's output for bugs,
missed edge cases, and style issues before the Tester Agent runs.
"""

from app.core.llm import run_llm
from app.prompts.reviewer_prompt import REVIEWER_SYSTEM_PROMPT

TEMPERATURE = 0.2


async def run_reviewer_agent(plan: str, research_notes: str, generated_code: str) -> str:
    """Returns review notes for the generated code as plain text."""
    combined_input = (
        f"Plan from Planner Agent:\n{plan}\n\n"
        f"Research notes:\n{research_notes}\n\n"
        f"Generated code:\n{generated_code}"
    )
    return await run_llm("reviewer", REVIEWER_SYSTEM_PROMPT, combined_input, TEMPERATURE)
