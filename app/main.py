"""FastAPI application entrypoint.

Run locally:   uvicorn app.main:app --reload
Docs:          http://localhost:8000/docs
Metrics:       http://localhost:8000/metrics
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from prometheus_fastapi_instrumentator import Instrumentator

from app import __version__
from app.config import get_settings
from app.exceptions import register_exception_handlers
from app.logging_config import setup_logging
from app.migrations import run_migrations
from app.ratelimit import limiter
from app.routers import health, items, links

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    if not settings.api_key:
        if settings.environment != "development":
            # Fail fast: never run an unprotected management API outside dev.
            raise RuntimeError(
                "API_KEY must be set when ENVIRONMENT is not 'development'"
            )
        logger.warning("API_KEY is not set — API key auth is DISABLED (dev only)")
    # Bring the DB schema up to date. Disable with AUTO_MIGRATE=false when
    # migrations run as a separate deploy step.
    if settings.auto_migrate:
        run_migrations()
    logger.info("Application startup complete (version=%s)", __version__)
    yield
    logger.info("Application shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        debug=settings.debug,
        lifespan=lifespan,
    )

    register_exception_handlers(app)
    app.state.limiter = limiter  # required by slowapi's @limiter.limit

    # Expose Prometheus metrics at /metrics
    Instrumentator().instrument(app).expose(app, endpoint="/metrics", tags=["metrics"])

    app.include_router(health.router)
    app.include_router(items.router, prefix=settings.api_prefix)
    app.include_router(links.router, prefix=settings.api_prefix)
    app.include_router(links.redirect_router)

    # Web UI: static assets under /static, the single-page app at /
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def ui() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/info", tags=["root"])
    def info() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": __version__,
            "environment": settings.environment,
            "docs": "/docs",
        }

    return app


app = create_app()
