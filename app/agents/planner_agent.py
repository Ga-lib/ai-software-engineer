"""
Planner Agent — takes a user's raw request and produces an ordered list of subtasks.
This is the first agent in the pipeline; its output feeds the Research and Coding agents.
"""

from app.core.llm import run_llm
from app.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT

# Low temperature: we want consistent, structured plans, not creativity.
TEMPERATURE = 0.2


async def run_planner_agent(user_prompt: str) -> str:
    """Runs the Planner Agent on a user's request and returns the plan as plain text."""
    combined_input = f"Original request:\n{user_prompt}"
    return await run_llm("planner", PLANNER_SYSTEM_PROMPT, combined_input, TEMPERATURE)
