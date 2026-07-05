"""FastAPI application factory and ASGI entry point."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.assistant import router as assistant_router
from app.api.analytics import router as analytics_router
from app.api.anomalies import router as anomalies_router
from app.api.executive import router as executive_router
from app.api.rag import router as rag_router
from app.api.routes import router
from app.config.logging import configure_logging
from app.config.settings import settings
from app.repositories.exceptions import AnalyticsDataUnavailable
from app.repositories.assistant import UnsafeSQL
from app.repositories.rag import EmbeddingModelMismatch, IndexNotReady
from app.services.assistant import AssistantModelError, UnsupportedQuestion

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    configure_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
    )
    application.include_router(router)
    application.include_router(analytics_router)
    application.include_router(anomalies_router)
    application.include_router(executive_router)
    application.include_router(assistant_router)
    application.include_router(rag_router)

    @application.exception_handler(AnalyticsDataUnavailable)
    async def analytics_unavailable_handler(
        request: Request, exc: AnalyticsDataUnavailable
    ) -> JSONResponse:
        """Return a stable response when processed analytics data is absent."""
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )

    @application.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(
        request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        """Hide database internals while reporting temporary unavailability."""
        logger.exception("Database operation failed", exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Analytics database unavailable"},
        )

    @application.exception_handler(UnsupportedQuestion)
    async def unsupported_question_handler(
        request: Request, exc: UnsupportedQuestion
    ) -> JSONResponse:
        """Explain when the loaded datasets cannot support a question."""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": str(exc)},
        )

    @application.exception_handler(UnsafeSQL)
    async def unsafe_sql_handler(request: Request, exc: UnsafeSQL) -> JSONResponse:
        """Reject generated SQL that fails the deterministic safety policy."""
        logger.warning("Rejected assistant SQL: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "The generated query did not pass the SQL safety policy"},
        )

    @application.exception_handler(AssistantModelError)
    async def assistant_model_error_handler(
        request: Request, exc: AssistantModelError
    ) -> JSONResponse:
        """Return a controlled response when GPT is unavailable or misconfigured."""
        logger.exception("AI assistant model failure", exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "AI assistant is temporarily unavailable"},
        )

    @application.exception_handler(IndexNotReady)
    async def index_not_ready_handler(
        request: Request, exc: IndexNotReady
    ) -> JSONResponse:
        """Prompt clients to ingest SOP documents before asking questions."""
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @application.exception_handler(EmbeddingModelMismatch)
    async def embedding_mismatch_handler(
        request: Request, exc: EmbeddingModelMismatch
    ) -> JSONResponse:
        """Prevent queries against vectors created by another embedding model."""
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    return application


app = create_app()
