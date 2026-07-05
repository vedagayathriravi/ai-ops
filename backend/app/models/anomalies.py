"""Response contracts for machine-learning anomaly detection."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AnomalyPoint(BaseModel):
    """One detected operational outlier with supporting metrics."""

    label: str
    metric: str
    value: float
    anomaly_score: float
    details: dict[str, Any] = Field(default_factory=dict)


class AnomalyCategory(BaseModel):
    """Availability and results for one business anomaly detector."""

    name: str
    available: bool
    reason: str | None = None
    observations: int = Field(ge=0)
    anomalies: list[AnomalyPoint]


class AnomalyResponse(BaseModel):
    """Complete anomaly-detection run across requested categories."""

    generated_at: datetime
    categories: list[AnomalyCategory]
