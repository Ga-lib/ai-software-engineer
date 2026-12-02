"""
Research Agent — takes the Planner's output and gathers relevant technical context
(best practices, libraries, edge cases) before the Coding Agent implements anything.
"""

import logging

from app.core.config import get_settings
from app.core.llm import run_llm
from app.prompts.research_prompt import RESEARCH_SYSTEM_PROMPT
from app.tools.stackoverflow import SearchError, SearchResult, search_stackoverflow

logger = logging.getLogger(__name__)

TEMPERATURE = 0.3


async def find_related_questions(user_prompt: str) -> list[SearchResult]:
    """Searches Stack Overflow for the request. Returns [] if search is off or fails."""
    settings = get_settings()
    if not settings.research_web_search or settings.llm_provider == "fake":
        return []
    try:
        return await search_stackoverflow(user_prompt, timeout=settings.search_timeout)
    except SearchError as exc:
        logger.warning("Research agent continuing without web search: %s", exc)
        return []


async def run_research_agent(user_prompt: str, plan: str) -> str:
    """
    Runs the Research Agent on the original request and the plan; returns research notes.
    Related Stack Overflow questions are given to the model, and the ones found are
    listed under "Sources" so every link in the notes is real.
    """
    results = await find_related_questions(user_prompt)

    combined_input = (
        f"Original request:\n{user_prompt}\n\n"
        f"Plan from Planner Agent:\n{plan}"
    )
    if results:
        combined_input += "\n\nRelated Stack Overflow questions:\n" + "\n".join(
            r.as_line() for r in results
        )

    notes = await run_llm("research", RESEARCH_SYSTEM_PROMPT, combined_input, TEMPERATURE)
    if results:
        notes += "\n\nSources (Stack Overflow search):\n" + "\n".join(r.as_line() for r in results)
    return notes
