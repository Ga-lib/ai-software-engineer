"""
Tests for the agents' tools: the generated-test runner and the Stack Overflow search.
No network access is needed: the search uses httpx.MockTransport.
"""

import os

import httpx
import pytest

from app.agents import research_agent
from app.core.config import get_settings
from app.tools import stackoverflow
from app.tools.stackoverflow import SearchError, search_stackoverflow
from app.tools.test_runner import extract_code, run_generated_tests

CODE = "```python\ndef add(a, b):\n    return a + b\n```"


def _tests(body: str) -> str:
    return f"```python\nfrom solution import add\n\n{body}\n```"


# ---------- test runner ----------

def test_extract_code_takes_the_first_python_block():
    text = "Here you go:\n```python\nx = 1\n```\nand\n```python\ny = 2\n```"
    assert extract_code(text) == "x = 1\n"


def test_extract_code_without_fence_returns_the_text():
    assert extract_code("x = 1") == "x = 1\n"


async def test_passing_tests_are_reported_as_passed():
    report = await run_generated_tests(CODE, _tests("def test_add():\n    assert add(1, 2) == 3"))
    assert report.outcome == "passed"
    assert "1 passed" in report.summary
    assert report.as_markdown().startswith("**PASSED**")


async def test_failing_tests_are_reported_with_counts():
    body = "def test_ok():\n    assert add(0, 0) == 0\n\ndef test_wrong():\n    assert add(1, 2) == 4"
    report = await run_generated_tests(CODE, _tests(body))
    assert report.outcome == "failed"
    assert "1 failed, 1 passed" in report.summary


async def test_import_errors_are_reported_as_errors():
    report = await run_generated_tests(CODE, "```python\nfrom solution import missing\n```")
    assert report.outcome == "error"


async def test_endless_tests_are_stopped_by_the_timeout():
    body = "def test_forever():\n    while True:\n        pass"
    report = await run_generated_tests(CODE, _tests(body), timeout=2)
    assert report.outcome == "timeout"


async def test_generated_code_cannot_see_server_secrets(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "secret-value")
    body = "import os\n\ndef test_no_secrets():\n    assert 'GROQ_API_KEY' not in os.environ"
    report = await run_generated_tests(CODE, _tests(body))
    assert report.outcome == "passed", report.output
    assert os.environ["GROQ_API_KEY"] == "secret-value"


# ---------- Stack Overflow search ----------

def _client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_search_parses_results_and_unescapes_titles():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["site"] == "stackoverflow"
        assert request.url.params["q"] == "check if number is prime"
        assert request.url.params["tagged"] == "python"
        return httpx.Response(200, json={"items": [
            {"title": "Fastest way to check if a number is prime &amp; why", "link": "https://so/q/1",
             "score": 42, "is_answered": True},
            {"title": "No link, skipped", "score": 1},
        ]})

    async with _client(handler) as client:
        results = await search_stackoverflow("Write a Python function to check if a number is prime", client=client)

    assert len(results) == 1
    assert results[0].title == "Fastest way to check if a number is prime & why"
    assert results[0].as_line() == "- Fastest way to check if a number is prime & why (score 42, answered): https://so/q/1"


def test_build_query_drops_filler_words():
    assert stackoverflow.build_query("Write a Python function that validates an email address.") == "validates email address"


async def test_search_errors_are_wrapped():
    async with _client(lambda request: httpx.Response(502)) as client:
        with pytest.raises(SearchError):
            await search_stackoverflow("anything", client=client)


# ---------- Research agent with search ----------

@pytest.fixture
def groq_with_search(monkeypatch):
    """Pretends a real provider is configured, but replaces the model call."""
    settings = get_settings()
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(settings, "research_web_search", True)
    seen = {}

    async def fake_run_llm(agent_name, system_prompt, user_input, temperature):
        seen["input"] = user_input
        return "Use trial division up to sqrt(n)."

    monkeypatch.setattr(research_agent, "run_llm", fake_run_llm)
    return seen


async def test_research_agent_uses_search_results_and_lists_sources(groq_with_search, monkeypatch):
    async def fake_search(query, timeout):
        return [stackoverflow.SearchResult("Check prime in Python", "https://so/q/1", 10, True)]

    monkeypatch.setattr(research_agent, "search_stackoverflow", fake_search)
    notes = await research_agent.run_research_agent("Check if a number is prime", "1. Do it")

    assert "Related Stack Overflow questions:\n- Check prime in Python" in groq_with_search["input"]
    assert notes.startswith("Use trial division")
    assert notes.endswith("Sources (Stack Overflow search):\n- Check prime in Python (score 10, answered): https://so/q/1")


async def test_research_agent_continues_when_search_fails(groq_with_search, monkeypatch):
    async def broken_search(query, timeout):
        raise SearchError("network down")

    monkeypatch.setattr(research_agent, "search_stackoverflow", broken_search)
    notes = await research_agent.run_research_agent("Check if a number is prime", "1. Do it")

    assert notes == "Use trial division up to sqrt(n)."
    assert "Stack Overflow" not in groq_with_search["input"]
