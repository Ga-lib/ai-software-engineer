"""
Stack Overflow search, used by the Research Agent to ground its notes in real Q&A.

Uses the public Stack Exchange API: free, no key needed (about 300 requests a day
per IP address without a key).
"""

import html
import logging
import re
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

SEARCH_URL = "https://api.stackexchange.com/2.3/search/advanced"


# Words that describe the request but don't help find answers ("Write a Python function that ...").
_FILLER = re.compile(
    r"\b(please|write|create|build|implement|make|generate|code|a|an|the|simple|small|"
    r"python|function|program|script|class|method|that|which|to|for|me|i|want|need|can|you|should|"
    r"of|and|them|it|its|my|some|given)\b",
    re.IGNORECASE,
)


def build_query(request: str, max_words: int = 8) -> str:
    """Turns a request into a short keyword query, e.g. 'validates email address'."""
    words = _FILLER.sub(" ", request.splitlines()[0] if request else "").split()
    words = [w for w in (w.strip(".,;:!?\"'()") for w in words) if w][:max_words]
    return " ".join(words)[:200] if words else request[:200]


@dataclass(frozen=True)
class SearchResult:
    title: str
    link: str
    score: int
    is_answered: bool

    def as_line(self) -> str:
        answered = "answered" if self.is_answered else "no accepted answer"
        return f"- {self.title} (score {self.score}, {answered}): {self.link}"


class SearchError(RuntimeError):
    """Raised when the search request fails or returns something unexpected."""


async def search_stackoverflow(
    query: str,
    limit: int = 5,
    timeout: float = 8.0,
    client: httpx.AsyncClient | None = None,
) -> list[SearchResult]:
    """Returns the most relevant Stack Overflow questions for `query`."""
    params = {
        "order": "desc",
        "sort": "relevance",
        "q": build_query(query),
        "tagged": "python",
        "site": "stackoverflow",
        "pagesize": str(limit),
    }
    owns_client = client is None
    client = client or httpx.AsyncClient(timeout=timeout)
    try:
        response = await client.get(SEARCH_URL, params=params)
        response.raise_for_status()
        items = response.json().get("items", [])
    except (httpx.HTTPError, ValueError) as exc:
        raise SearchError(f"Stack Overflow search failed: {exc}") from exc
    finally:
        if owns_client:
            await client.aclose()

    results = [
        SearchResult(
            title=html.unescape(item.get("title", "")),
            link=item.get("link", ""),
            score=int(item.get("score", 0)),
            is_answered=bool(item.get("is_answered", False)),
        )
        for item in items
        if item.get("link")
    ]
    logger.info("Stack Overflow search returned %d results", len(results))
    return results[:limit]
