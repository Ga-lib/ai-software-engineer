"""
Tests for the task service layer, particularly `run_agent_pipeline`.
The database session and LangGraph graph are mocked so these tests focus on
how the service reacts to each graph update and to failures.
"""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.models.task import Task, TaskStatus
from app.services import task_service

GRAPH_UPDATES = [
    {"planner": {"plan": "1. Write function"}},
    {"research": {"research_notes": "No special considerations"}},
    {"coding": {"generated_code": "```python\ndef hello(): return 'hi'\n```"}},
    {"reviewer": {"review_notes": "Looks correct"}},
    {"tester": {
        "test_results": "```python\ndef test_hello(): assert hello() == 'hi'\n```",
        "test_report": "**PASSED**: 1 passed in 0.01s",
    }},
    {"documentation": {"documentation": "## hello()\nReturns a greeting."}},
]


def _mock_session_for(task):
    """Builds a mocked AsyncSessionLocal() context manager that returns `task`."""
    mock_db_result = MagicMock()
    mock_db_result.scalar_one_or_none.return_value = task

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_db_result

    mock_session_cm = AsyncMock()
    mock_session_cm.__aenter__.return_value = mock_session
    mock_session_cm.__aexit__.return_value = False
    return mock_session, mock_session_cm


def _fake_astream(updates, fail_after=None, recorder=None, task=None):
    """Returns a replacement for agent_graph.astream that yields `updates`."""

    async def astream(*_args, **_kwargs):
        for i, update in enumerate(updates):
            if fail_after is not None and i == fail_after:
                raise RuntimeError("Groq API is down")
            if recorder is not None:
                recorder.append(task.status)
            yield update

    return astream


@pytest.mark.asyncio
async def test_run_agent_pipeline_marks_task_completed_on_success():
    """A successful run ends COMPLETED with every structured field populated."""
    fake_task = Task(id=uuid4(), prompt="Write a hello world function")
    fake_task.status = TaskStatus.PENDING
    mock_session, mock_session_cm = _mock_session_for(fake_task)

    with patch(
        "app.services.task_service.AsyncSessionLocal", return_value=mock_session_cm
    ), patch(
        "app.services.task_service.agent_graph.astream", new=_fake_astream(GRAPH_UPDATES)
    ):
        await task_service.run_agent_pipeline(fake_task.id)

    assert fake_task.status == TaskStatus.COMPLETED
    assert fake_task.plan == "1. Write function"
    assert fake_task.generated_code.startswith("```python")
    assert fake_task.documentation == "## hello()\nReturns a greeting."
    assert "## Review Notes\nLooks correct" in fake_task.result
    assert fake_task.test_report == "**PASSED**: 1 passed in 0.01s"
    assert "## Test Run\n**PASSED**" in fake_task.result
    assert fake_task.error_message is None
    # One commit to start, one per agent, one to finish.
    assert mock_session.commit.await_count == 1 + len(GRAPH_UPDATES) + 1


@pytest.mark.asyncio
async def test_run_agent_pipeline_moves_through_every_stage():
    """The status follows the agent that is currently running."""
    fake_task = Task(id=uuid4(), prompt="Write a hello world function")
    _, mock_session_cm = _mock_session_for(fake_task)
    seen: list[TaskStatus] = []

    with patch(
        "app.services.task_service.AsyncSessionLocal", return_value=mock_session_cm
    ), patch(
        "app.services.task_service.agent_graph.astream",
        new=_fake_astream(GRAPH_UPDATES, recorder=seen, task=fake_task),
    ):
        await task_service.run_agent_pipeline(fake_task.id)

    assert seen == [
        TaskStatus.PLANNING,
        TaskStatus.RESEARCHING,
        TaskStatus.CODING,
        TaskStatus.REVIEWING,
        TaskStatus.TESTING,
        TaskStatus.DOCUMENTING,
    ]


@pytest.mark.asyncio
async def test_run_agent_pipeline_keeps_partial_output_on_failure():
    """A failure mid-pipeline marks the task FAILED but keeps finished agents' output."""
    fake_task = Task(id=uuid4(), prompt="Write something that breaks")
    fake_task.status = TaskStatus.PENDING
    _, mock_session_cm = _mock_session_for(fake_task)

    with patch(
        "app.services.task_service.AsyncSessionLocal", return_value=mock_session_cm
    ), patch(
        "app.services.task_service.agent_graph.astream",
        new=_fake_astream(GRAPH_UPDATES, fail_after=2),
    ):
        await task_service.run_agent_pipeline(fake_task.id)

    assert fake_task.status == TaskStatus.FAILED
    assert fake_task.error_message == "Groq API is down"
    assert fake_task.plan == "1. Write function"
    assert fake_task.research_notes == "No special considerations"
    assert fake_task.generated_code is None


@pytest.mark.asyncio
async def test_run_agent_pipeline_fails_if_an_agent_produced_nothing():
    """If the graph ends without every agent's output, the task must not be COMPLETED."""
    fake_task = Task(id=uuid4(), prompt="Write a hello world function")
    _, mock_session_cm = _mock_session_for(fake_task)

    with patch(
        "app.services.task_service.AsyncSessionLocal", return_value=mock_session_cm
    ), patch(
        "app.services.task_service.agent_graph.astream", new=_fake_astream(GRAPH_UPDATES[:3])
    ):
        await task_service.run_agent_pipeline(fake_task.id)

    assert fake_task.status == TaskStatus.FAILED
    assert "review_notes" in fake_task.error_message


@pytest.mark.asyncio
async def test_run_agent_pipeline_handles_missing_task():
    """If the task_id doesn't correspond to a real row, the function returns without raising."""
    _, mock_session_cm = _mock_session_for(None)

    with patch(
        "app.services.task_service.AsyncSessionLocal", return_value=mock_session_cm
    ):
        await task_service.run_agent_pipeline(uuid4())
