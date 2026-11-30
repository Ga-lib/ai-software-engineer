"""
Shared pytest fixtures used across the test suite.

Tests run fully offline: the fake LLM provider replaces Groq, and a throwaway
SQLite file replaces Supabase. Environment variables are set before the app is
imported, because settings and the database engine are created at import time.
"""

import os
import tempfile
from pathlib import Path

_TEST_DB = Path(tempfile.mkdtemp()) / "test.db"
os.environ["LLM_PROVIDER"] = "fake"
os.environ["FAKE_LLM_DELAY"] = "0"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB}"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.database.base import Base  # noqa: E402
from app.database.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
async def db_tables():
    """Creates fresh tables for one test and drops them afterwards."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    """
    An async HTTP client that talks directly to our FastAPI app in-memory,
    without needing a running server on a real port.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
