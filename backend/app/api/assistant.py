"""Thin HTTP controller for natural-language analytics questions."""

import os

from fastapi import APIRouter, Depends
from langchain_openai import ChatOpenAI
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.database.dependencies import get_db
from app.models.assistant import AssistantRequest, AssistantResponse
from app.repositories.assistant import AssistantRepository
from app.services.assistant import AssistantModelError, AssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])


def get_assistant_service(db: Session = Depends(get_db)) -> AssistantService:
    """Construct a request-scoped assistant with shared database infrastructure."""
    if not os.getenv("OPENAI_API_KEY"):
        raise AssistantModelError("OPENAI_API_KEY is not configured")
    repository = AssistantRepository(
        db.get_bind(), settings.ai_max_result_rows, settings.ai_sql_timeout_ms
    )
    model = ChatOpenAI(
        model=settings.openai_model,
        max_retries=2,
        timeout=30,
        use_responses_api=True,
    )
    return AssistantService(repository, model)


@router.post("", response_model=AssistantResponse)
def ask_assistant(
    request: AssistantRequest,
    service: AssistantService = Depends(get_assistant_service),
) -> AssistantResponse:
    """Answer an analytics question with auditable SQL and evidence."""
    return AssistantResponse.model_validate(service.ask(request.question))
