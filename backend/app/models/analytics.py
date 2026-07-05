"""Stable response contracts for analytics endpoints."""

from typing import Any

from pydantic import BaseModel, Field


class PageResponse(BaseModel):
    """Paginated collection containing schema-flexible processed records."""

    items: list[dict[str, Any]]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


class KPIResponse(BaseModel):
    """Top-level operational and customer-review indicators."""

    total_orders: int
    delivered_orders: int | None = None
    late_orders: int | None = None
    average_delivery_days: float | None = None
    total_reviews: int
    average_rating: float | None = None


class DashboardResponse(BaseModel):
    """Dashboard summary containing KPIs and recent activity."""

    kpis: KPIResponse
    recent_orders: list[dict[str, Any]]
    recent_reviews: list[dict[str, Any]]
