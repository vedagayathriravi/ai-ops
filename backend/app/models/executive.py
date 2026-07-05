"""Structured contracts for executive intelligence reports."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class RootCause(BaseModel):
    """Evidence-linked explanation of an operational outcome."""

    title: str
    analysis: str
    evidence: list[str]
    confidence: Literal["low", "medium", "high"]


class Recommendation(BaseModel):
    """Prioritized and accountable business action."""

    priority: Literal["low", "medium", "high", "critical"]
    action: str
    rationale: str
    owner: str
    timeframe: str


class BusinessRisk(BaseModel):
    """Business risk with likelihood, impact, and mitigation."""

    category: str
    description: str
    likelihood: Literal["low", "medium", "high"]
    impact: Literal["low", "medium", "high", "critical"]
    mitigation: str


class ExecutiveNarrative(BaseModel):
    """Structured GPT output generated strictly from supplied evidence."""

    executive_summary: str
    performance_highlights: list[str]
    customer_voice: list[str]
    root_causes: list[RootCause]
    recommendations: list[Recommendation]
    risks: list[BusinessRisk]
    data_gaps: list[str]


class ExecutiveReport(BaseModel):
    """Auditable executive report combining facts and generated interpretation."""

    report_type: str
    period_start: date
    period_end: date
    generated_at: datetime
    kpis: dict[str, Any]
    executive_summary: str
    performance_highlights: list[str]
    customer_voice: list[str]
    root_causes: list[RootCause]
    recommendations: list[Recommendation]
    risks: list[BusinessRisk]
    data_gaps: list[str]


class RootCauseRequest(BaseModel):
    """Optional executive focus question for root-cause analysis."""

    question: str = Field(min_length=3, max_length=1000)
