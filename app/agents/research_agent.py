"""
Research Agent — takes the Planner's output and gathers relevant technical context
(best practices, libraries, edge cases) before the Coding Agent implements anything.
"""

from app.core.llm import run_llm
from app.prompts.research_prompt import RESEARCH_SYSTEM_PROMPT

TEMPERATURE = 0.3


async def run_research_agent(user_prompt: str, plan: str) -> str:
    """Runs the Research Agent on the original request and the plan; returns research notes."""
    combined_input = (
        f"Original request:\n{user_prompt}\n\n"
        f"Plan from Planner Agent:\n{plan}"
    )
    return await run_llm("research", RESEARCH_SYSTEM_PROMPT, combined_input, TEMPERATURE)
