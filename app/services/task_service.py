"""
Business logic for creating and retrieving tasks, and running the agent pipeline on them.
Routes call into this layer instead of talking to the database or agents directly.
"""

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import AsyncSessionLocal
from app.graph.workflow import agent_graph
from app.models.task import Task, TaskStatus
from app.schemas.task import TaskCreate

logger = logging.getLogger(__name__)

# Output fields written by the agents, in pipeline order.
AGENT_FIELDS = (
    "plan",
    "research_notes",
    "generated_code",
    "review_notes",
    "test_results",
    "documentation",
)

# Saved when present, but not required: it is only filled when tests are run.
OPTIONAL_FIELDS = ("test_report",)

# After a graph node finishes, the task moves to the stage of the next agent.
NEXT_STATUS = {
    "planner": TaskStatus.RESEARCHING,
    "research": TaskStatus.CODING,
    "coding": TaskStatus.REVIEWING,
    "reviewer": TaskStatus.TESTING,
    "tester": TaskStatus.DOCUMENTING,
}


async def create_task(db: AsyncSession, task_in: TaskCreate) -> Task:
    """Creates a new task row from a validated request and persists it."""
    task = Task(prompt=task_in.prompt)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    logger.info("Created task %s", task.id)
    return task


async def get_task(db: AsyncSession, task_id: uuid.UUID) -> Task | None:
    """Fetches a single task by its ID, or None if it doesn't exist."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    return result.scalar_one_or_none()


async def list_tasks(db: AsyncSession, limit: int = 50) -> list[Task]:
    """Fetches the most recent tasks, newest first."""
    result = await db.execute(
        select(Task).order_by(Task.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


def build_combined_result(task: Task) -> str:
    """Joins every agent's output into one Markdown summary."""
    return (
        f"## Plan\n{task.plan or ''}\n\n"
        f"## Research Notes\n{task.research_notes or ''}\n\n"
        f"## Generated Code\n{task.generated_code or ''}\n\n"
        f"## Review Notes\n{task.review_notes or ''}\n\n"
        f"## Generated Tests\n{task.test_results or ''}\n\n"
        f"## Test Run\n{task.test_report or 'Not run.'}\n\n"
        f"## Documentation\n{task.documentation or ''}"
    )


async def run_agent_pipeline(task_id: uuid.UUID) -> None:
    """
    Runs the full LangGraph agent pipeline for a given task, persisting progress
    after every agent so clients polling GET /tasks/{id} can watch each stage.

    This function opens its OWN database session since it runs as a background task,
    after the original request's session has already closed.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()

        if task is None:
            logger.error("Pipeline could not find task %s", task_id)
            return

        try:
            task.status = TaskStatus.PLANNING
            await db.commit()
            logger.info("Task %s started via LangGraph pipeline", task_id)

            initial_state = {
                "task_id": str(task.id),
                "user_prompt": task.prompt,
                "plan": "",
                "research_notes": "",
                "generated_code": "",
                "review_notes": "",
                "test_results": "",
                "test_report": "",
                "documentation": "",
                "error": "",
            }

            # stream_mode="updates" yields {node_name: {field: value}} after each node.
            async for update in agent_graph.astream(initial_state, stream_mode="updates"):
                for node_name, output in update.items():
                    for field, value in (output or {}).items():
                        if field in AGENT_FIELDS or field in OPTIONAL_FIELDS:
                            setattr(task, field, value)
                    if node_name in NEXT_STATUS:
                        task.status = NEXT_STATUS[node_name]
                    logger.info("Task %s: %s finished", task_id, node_name)
                await db.commit()

            missing = [field for field in AGENT_FIELDS if not getattr(task, field)]
            if missing:
                raise RuntimeError(f"Pipeline finished without output for: {', '.join(missing)}")

            # Combined summary, kept for convenience/backward compatibility.
            task.result = build_combined_result(task)
            task.status = TaskStatus.COMPLETED
            await db.commit()
            logger.info("Task %s completed", task_id)

        except Exception as exc:  # noqa: BLE001 -- we want to catch any pipeline failure here
            logger.exception("Task %s failed during pipeline execution", task_id)
            task.status = TaskStatus.FAILED
            task.error_message = str(exc) or exc.__class__.__name__
            await db.commit()
