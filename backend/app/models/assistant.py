"""Request, response, and internal structured-output models for the AI assistant."""

from typing import Any

from pydantic import BaseModel, Field


class AssistantRequest(BaseModel):
    """Natural-language analytics question submitted by an API consumer."""

    question: str = Field(min_length=3, max_length=1000)


class AssistantResponse(BaseModel):
    """Auditable assistant response containing its query and interpretation."""

    sql: str
    results: list[dict[str, Any]]
    business_explanation: str


class SQLPlan(BaseModel):
    """Structured GPT output for the SQL planning stage."""

    can_answer: bool
    sql: str | None
    reason: str


class BusinessAnalysis(BaseModel):
    """Structured GPT output for evidence-grounded business analysis."""

    business_explanation: str
