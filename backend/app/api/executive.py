"""Thin HTTP controllers for executive reports and decision support."""

import os
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.database.dependencies import get_db
from app.models.executive import ExecutiveReport, RootCauseRequest
from app.repositories.anomalies import AnomalyRepository
from app.repositories.executive import ExecutiveRepository
from app.repositories.rag import RAGRepository
from app.services.anomalies import AnomalyService
from app.services.assistant import AssistantModelError
from app.services.executive import ExecutiveService

router = APIRouter(prefix="/executive", tags=["executive"])


def get_executive_service(db: Session = Depends(get_db)) -> ExecutiveService:
    """Assemble period analytics, anomalies, SOP retrieval, and GPT."""
    if not os.getenv("OPENAI_API_KEY"):
        raise AssistantModelError("OPENAI_API_KEY is not configured")
    anomaly_service = AnomalyService(
        AnomalyRepository(db, settings.anomaly_max_rows),
        settings.anomaly_contamination,
        settings.anomaly_min_samples,
        settings.anomaly_max_results,
    )
    embeddings = OpenAIEmbeddings(model=settings.embedding_model)
    rag_repository = RAGRepository(
        settings.faiss_index_path, embeddings, settings.embedding_model
    )
    model = ChatOpenAI(
        model=settings.openai_model,
        max_retries=2,
        timeout=60,
        use_responses_api=True,
    )
    return ExecutiveService(
        ExecutiveRepository(db), anomaly_service, rag_repository, model
    )


def _as_of(value: date | None) -> date:
    return value or datetime.now(timezone.utc).date()


@router.get("/reports/weekly", response_model=ExecutiveReport)
def weekly_report(
    as_of: date | None = Query(None),
    service: ExecutiveService = Depends(get_executive_service),
) -> ExecutiveReport:
    result = service.generate(
        "weekly", _as_of(as_of), 7, "Weekly operational performance and emerging risks"
    )
    return ExecutiveReport.model_validate(result)


@router.get("/reports/monthly", response_model=ExecutiveReport)
def monthly_report(
    as_of: date | None = Query(None),
    service: ExecutiveService = Depends(get_executive_service),
) -> ExecutiveReport:
    result = service.generate(
        "monthly", _as_of(as_of), 30, "Monthly performance, trends, and strategic priorities"
    )
    return ExecutiveReport.model_validate(result)


@router.post("/root-cause", response_model=ExecutiveReport)
def root_cause_analysis(
    request: RootCauseRequest,
    as_of: date | None = Query(None),
    service: ExecutiveService = Depends(get_executive_service),
) -> ExecutiveReport:
    result = service.generate("root_cause", _as_of(as_of), 30, request.question)
    return ExecutiveReport.model_validate(result)


@router.get("/recommendations", response_model=ExecutiveReport)
def business_recommendations(
    as_of: date | None = Query(None),
    service: ExecutiveService = Depends(get_executive_service),
) -> ExecutiveReport:
    result = service.generate(
        "recommendations", _as_of(as_of), 30, "Prioritized business recommendations"
    )
    return ExecutiveReport.model_validate(result)


@router.get("/risks", response_model=ExecutiveReport)
def risk_assessment(
    as_of: date | None = Query(None),
    service: ExecutiveService = Depends(get_executive_service),
) -> ExecutiveReport:
    result = service.generate(
        "risk_assessment", _as_of(as_of), 30, "Business risk assessment and mitigations"
    )
    return ExecutiveReport.model_validate(result)
