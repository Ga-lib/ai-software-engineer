"""
Shared LLM access for every agent.

All six agents call `run_llm`, so the provider, model and error handling live in
one place instead of being copied into each agent file.
"""

import asyncio
import logging
import textwrap
from dataclasses import dataclass

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMConfigurationError(RuntimeError):
    """Raised when the configured LLM provider can't be used (e.g. missing API key)."""


@dataclass
class _FakeResponse:
    content: str


class FakeAgentLLM:
    """
    Offline stand-in for the real model, used when LLM_PROVIDER=fake.

    It returns clearly labelled, deterministic output in the format each agent's
    prompt asks for. This makes it possible to run the full pipeline, the web UI
    and the end-to-end tests without an API key or network access.
    It does NOT solve the request -- switch to LLM_PROVIDER=groq for real results.
    """

    def __init__(self, agent_name: str, delay: float = 0.0) -> None:
        self.agent_name = agent_name
        self.delay = delay

    async def ainvoke(self, messages: list[BaseMessage]) -> _FakeResponse:
        if self.delay:
            await asyncio.sleep(self.delay)
        request = _extract_request(messages[-1].content)
        builder = _FAKE_OUTPUTS.get(self.agent_name, _fake_generic)
        return _FakeResponse(content=builder(request))


def _extract_request(human_input: str) -> str:
    """Pulls the user's original request out of an agent's combined input."""
    marker = "Original request:\n"
    if marker in human_input:
        return human_input.split(marker, 1)[1].split("\n\n", 1)[0].strip()
    return human_input.strip().splitlines()[0] if human_input.strip() else ""


def _short(request: str) -> str:
    return textwrap.shorten(request, width=80, placeholder="...") or "the request"


def _fake_planner(request: str) -> str:
    return (
        f"[offline demo] Plan for: {_short(request)}\n"
        "1. Clarify inputs, outputs and edge cases\n"
        "2. Research standard approaches and pitfalls\n"
        "3. Implement a single, well-named Python function\n"
        "4. Review the code for bugs and missed edge cases\n"
        "5. Write pytest tests, including edge cases\n"
        "6. Document usage with an example"
    )


def _fake_research(request: str) -> str:
    return (
        "[offline demo] Research notes\n"
        "- Validate input types early and raise clear errors\n"
        "- Handle empty and boundary values explicitly\n"
        "- Prefer the standard library; no extra dependencies needed"
    )


def _fake_coding(request: str) -> str:
    # Quotes and backslashes would break the docstring, so drop them.
    summary = _short(request).replace('"', "").replace("\\", "")
    return (
        "```python\n"
        f'"""[offline demo] Placeholder implementation for: {summary}"""\n\n\n'
        "def solve(value):\n"
        '    """Returns the input unchanged. Replace with a real model for real code."""\n'
        "    if value is None:\n"
        '        raise ValueError("value must not be None")\n'
        "    return value\n"
        "```"
    )


def _fake_reviewer(request: str) -> str:
    return (
        "[offline demo] Review notes\n"
        "- Correctness: None input is rejected with a clear ValueError\n"
        "- Edge cases: add tests for None and for an ordinary value\n"
        "- Style: function and docstring are clear"
    )


def _fake_tester(request: str) -> str:
    return (
        "```python\n"
        "import pytest\n\n"
        "from solution import solve\n\n\n"
        "# Normal case\n"
        "def test_solve_returns_value():\n"
        "    assert solve(3) == 3\n\n\n"
        "# Edge case flagged by the reviewer\n"
        "def test_solve_rejects_none():\n"
        "    with pytest.raises(ValueError):\n"
        "        solve(None)\n"
        "```"
    )


def _fake_documentation(request: str) -> str:
    return (
        "## solve(value)\n\n"
        f"[offline demo] Documentation for: {_short(request)}\n\n"
        "**Parameters:** `value` -- any non-None value.\n\n"
        "**Returns:** the same value.\n\n"
        "**Raises:** `ValueError` if `value` is None.\n\n"
        "```python\n>>> solve(3)\n3\n```"
    )


def _fake_generic(request: str) -> str:
    return f"[offline demo] Output for: {_short(request)}"


_FAKE_OUTPUTS = {
    "planner": _fake_planner,
    "research": _fake_research,
    "coding": _fake_coding,
    "reviewer": _fake_reviewer,
    "tester": _fake_tester,
    "documentation": _fake_documentation,
}


def get_llm(agent_name: str, temperature: float):
    """Builds the chat model for one agent, based on the configured provider."""
    settings = get_settings()

    if settings.llm_provider == "fake":
        return FakeAgentLLM(agent_name, delay=settings.fake_llm_delay)

    if not settings.groq_api_key:
        raise LLMConfigurationError(
            "GROQ_API_KEY is not set. Add it to .env, or set LLM_PROVIDER=fake "
            "to run the pipeline offline."
        )

    # Imported here so offline/fake mode never needs the Groq client.
    from langchain_groq import ChatGroq

    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=temperature,
    )


async def run_llm(agent_name: str, system_prompt: str, user_input: str, temperature: float) -> str:
    """Sends one system + user message pair to the agent's model and returns the text reply."""
    logger.info("%s agent starting", agent_name.capitalize())

    llm = get_llm(agent_name, temperature)
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_input)]
    response = await llm.ainvoke(messages)
    text = response.content

    if not isinstance(text, str) or not text.strip():
        raise RuntimeError(f"{agent_name} agent returned an empty response")

    logger.info("%s agent finished, produced %d characters", agent_name.capitalize(), len(text))
    return text
