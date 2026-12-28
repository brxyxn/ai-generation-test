"""FastAPI application factory and ASGI entrypoint."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.modules.generation.router import router as generation_router
from app.modules.health.router import router as health_router
from app.shared.exceptions import register_exception_handlers

logger = logging.getLogger(__name__)

ROUTERS = (health_router, generation_router)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info("Starting %s (%s)", settings.app_name, settings.environment)
        yield
        app.state.engine.dispose()
        logger.info("Shutting down")

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )

    app.state.settings = settings
    # Connects lazily. Errors must not put stored user text, such as prompts, in the logs.
    app.state.engine = create_engine(settings.database_url, hide_parameters=True)

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_exception_handlers(app)
    for router in ROUTERS:
        app.include_router(router)
    return app


app = create_app()
