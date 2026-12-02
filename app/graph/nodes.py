"""
LangGraph node functions. Each node wraps one agent, reading what it needs from
the shared AgentState and writing its output back into that same state.
"""

import logging

from app.agents.coding_agent import run_coding_agent
from app.agents.documentation_agent import run_documentation_agent
from app.agents.planner_agent import run_planner_agent
from app.agents.research_agent import run_research_agent
from app.agents.reviewer_agent import run_reviewer_agent
from app.agents.tester_agent import run_tester_agent, run_tests_if_enabled
from app.graph.state import AgentState

logger = logging.getLogger(__name__)


async def planner_node(state: AgentState) -> dict:
    """Runs the Planner Agent and writes its output into state['plan']."""
    logger.info("Graph: running planner_node for task %s", state["task_id"])
    plan = await run_planner_agent(state["user_prompt"])
    return {"plan": plan}


async def research_node(state: AgentState) -> dict:
    """Runs the Research Agent and writes its output into state['research_notes']."""
    logger.info("Graph: running research_node for task %s", state["task_id"])
    research_notes = await run_research_agent(state["user_prompt"], state["plan"])
    return {"research_notes": research_notes}


async def coding_node(state: AgentState) -> dict:
    """Runs the Coding Agent and writes its output into state['generated_code']."""
    logger.info("Graph: running coding_node for task %s", state["task_id"])
    generated_code = await run_coding_agent(
        state["user_prompt"], state["plan"], state["research_notes"]
    )
    return {"generated_code": generated_code}


async def reviewer_node(state: AgentState) -> dict:
    """Runs the Reviewer Agent and writes its output into state['review_notes']."""
    logger.info("Graph: running reviewer_node for task %s", state["task_id"])
    review_notes = await run_reviewer_agent(
        state["plan"], state["research_notes"], state["generated_code"]
    )
    return {"review_notes": review_notes}


async def tester_node(state: AgentState) -> dict:
    """Runs the Tester Agent, then (if enabled) runs its tests against the generated code."""
    logger.info("Graph: running tester_node for task %s", state["task_id"])
    test_code = await run_tester_agent(state["generated_code"], state["review_notes"])
    test_report = await run_tests_if_enabled(state["generated_code"], test_code)
    return {"test_results": test_code, "test_report": test_report}


async def documentation_node(state: AgentState) -> dict:
    """Runs the Documentation Agent and writes its output into state['documentation']."""
    logger.info("Graph: running documentation_node for task %s", state["task_id"])
    documentation = await run_documentation_agent(
        state["user_prompt"], state["generated_code"], state["test_results"], state["test_report"]
    )
    return {"documentation": documentation}