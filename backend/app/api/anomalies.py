"""Thin HTTP controller for Isolation Forest anomaly results."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.database.dependencies import get_db
from app.models.anomalies import AnomalyResponse
from app.repositories.anomalies import AnomalyRepository
from app.services.anomalies import AnomalyService

AnomalyName = Literal[
    "delivery_spikes",
    "revenue_anomalies",
    "rating_drops",
    "seller_issues",
    "return_spikes",
]

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


def get_anomaly_service(db: Session = Depends(get_db)) -> AnomalyService:
    """Construct a request-scoped anomaly pipeline."""
    repository = AnomalyRepository(db, settings.anomaly_max_rows)
    return AnomalyService(
        repository,
        settings.anomaly_contamination,
        settings.anomaly_min_samples,
        settings.anomaly_max_results,
    )


@router.get("", response_model=AnomalyResponse)
def get_anomalies(
    category: Annotated[AnomalyName | None, Query()] = None,
    service: AnomalyService = Depends(get_anomaly_service),
) -> AnomalyResponse:
    """Detect all anomaly classes or one selected category."""
    return AnomalyResponse.model_validate(service.detect(category))
