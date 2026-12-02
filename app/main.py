"""
Entry point for the Multi-Agent AI Software Engineer API.
Serves the JSON API, the interactive API docs at /docs, and a small web UI at /.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes import tasks
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.database.session import get_db

settings = get_settings()
configure_logging(debug=settings.debug)

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Startup and shutdown logging."""
    logger.info(
        "Starting up '%s' v%s (debug=%s, llm_provider=%s)",
        settings.app_name,
        settings.app_version,
        settings.debug,
        settings.llm_provider,
    )
    if settings.llm_provider == "fake":
        logger.warning("LLM_PROVIDER=fake: agents return offline demo output, not real code")
    yield
    logger.info("Shutting down '%s'", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="A production-grade multi-agent system for AI-assisted software engineering.",
    version=settings.app_version,
    lifespan=lifespan,
)

app.include_router(tasks.router)


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
async def web_ui() -> FileResponse:
    """Serves the single-page web UI. HEAD is allowed for hosting health checks (e.g. Render)."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", tags=["System"])
async def health_check() -> dict:
    """Simple liveness check used by monitoring and deployment platforms."""
    logger.debug("Health check endpoint was called")
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "debug_mode": settings.debug,
        "llm_provider": settings.llm_provider,
        "model": "offline-demo" if settings.llm_provider == "fake" else settings.groq_model,
    }


@app.get("/health/db", tags=["System"])
async def health_check_db(db: AsyncSession = Depends(get_db)) -> dict:
    """Verifies the app can actually talk to the database."""
    result = await db.execute(text("SELECT 1"))
    value = result.scalar()
    logger.info("Database health check result: %s", value)
    return {"status": "ok", "database": "connected", "result": value}
