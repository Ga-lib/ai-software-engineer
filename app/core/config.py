"""
Centralized application configuration.
Reads values from environment variables / .env file using Pydantic Settings.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings, loaded from environment variables."""

    app_name: str = "Multi-Agent AI Software Engineer"
    app_version: str = "0.2.0"
    debug: bool = False

    # LLM provider.
    #   "groq" -- real Llama 3.3 70B calls through the Groq API (needs GROQ_API_KEY)
    #   "fake" -- offline demo model: no API key, no network, deterministic output
    llm_provider: Literal["groq", "fake"] = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Seconds the fake model waits per call, so the UI can show each stage running.
    fake_llm_delay: float = 0.8

    # Research Agent: look up related Stack Overflow questions (free, no key).
    # Skipped automatically when LLM_PROVIDER=fake.
    research_web_search: bool = True
    search_timeout: float = 8.0

    # Tester Agent: actually run the generated tests against the generated code.
    # Off by default because it executes AI-written code on this machine; see
    # app/tools/test_runner.py for the limits that apply.
    run_generated_tests: bool = False
    test_run_timeout: float = 30.0

    # Any SQLAlchemy async URL. Defaults to a local SQLite file so the app runs
    # without a hosted database; use postgresql+asyncpg://... (Supabase) in production.
    database_url: str = "sqlite+aiosqlite:///./ai_engineer.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.
    lru_cache ensures the .env file is only read once, not on every request.
    """
    return Settings()
