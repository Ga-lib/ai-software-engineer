"""
Coding Agent — takes the plan and research notes and generates working Python code.
This is the output the Reviewer and Tester agents will operate on next.
"""

from app.core.llm import run_llm
from app.prompts.coding_prompt import CODING_SYSTEM_PROMPT

# Lower temperature: code generation benefits from consistency.
TEMPERATURE = 0.1


async def run_coding_agent(user_prompt: str, plan: str, research_notes: str) -> str:
    """Returns the generated code (including markdown fences) as plain text."""
    combined_input = (
        f"Original request:\n{user_prompt}\n\n"
        f"Plan from Planner Agent:\n{plan}\n\n"
        f"Research notes:\n{research_notes}"
    )
    return await run_llm("coding", CODING_SYSTEM_PROMPT, combined_input, TEMPERATURE)
