"""
End-to-end tests: real FastAPI app, real LangGraph pipeline, real (SQLite) database.
Only the model is swapped for the offline fake provider, so these run in CI for free.
"""

import pytest

from app.core.config import get_settings

pytestmark = pytest.mark.usefixtures("db_tables")


async def test_task_runs_through_all_six_agents(client):
    response = await client.post("/tasks", json={"prompt": "Write a function that reverses a string"})
    assert response.status_code == 201
    task_id = response.json()["id"]

    # Starlette runs background tasks before the in-memory request returns,
    # so the pipeline has already finished here.
    task = (await client.get(f"/tasks/{task_id}")).json()

    assert task["status"] == "completed", task["error_message"]
    for field in ("plan", "research_notes", "generated_code", "review_notes", "test_results", "documentation"):
        assert task[field], f"{field} is empty"
    assert "reverses a string" in task["plan"]
    assert task["generated_code"].startswith("```python")
    assert task["result"].startswith("## Plan")

    listed = (await client.get("/tasks")).json()
    assert [t["id"] for t in listed] == [task_id]


async def test_generated_tests_are_run_when_enabled(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "run_generated_tests", True)

    task_id = (await client.post("/tasks", json={"prompt": 'Echo a "quoted" value'})).json()["id"]
    task = (await client.get(f"/tasks/{task_id}")).json()

    assert task["status"] == "completed", task["error_message"]
    assert task["test_report"].startswith("**PASSED**: 2 passed"), task["test_report"]
    assert "## Test Run\n**PASSED**" in task["result"]


async def test_generated_tests_are_not_run_by_default(client):
    task_id = (await client.post("/tasks", json={"prompt": "Anything"})).json()["id"]
    task = (await client.get(f"/tasks/{task_id}")).json()

    assert task["test_report"].startswith("**NOT RUN**")


async def test_missing_groq_key_fails_the_task_with_a_clear_message(client, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(settings, "groq_api_key", "")

    task_id = (await client.post("/tasks", json={"prompt": "Anything"})).json()["id"]
    task = (await client.get(f"/tasks/{task_id}")).json()

    assert task["status"] == "failed"
    assert "GROQ_API_KEY is not set" in task["error_message"]


async def test_unknown_task_returns_404(client):
    response = await client.get("/tasks/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


async def test_empty_prompt_is_rejected(client):
    response = await client.post("/tasks", json={"prompt": ""})
    assert response.status_code == 422


async def test_web_ui_is_served(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert "AI Software Engineer" in response.text


async def test_web_ui_answers_head_requests(client):
    response = await client.head("/")
    assert response.status_code == 200


async def test_database_health_check(client):
    body = (await client.get("/health/db")).json()
    assert body == {"status": "ok", "database": "connected", "result": 1}
