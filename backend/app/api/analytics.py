"""Thin HTTP controllers exposing analytics service operations."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.analytics import DashboardResponse, KPIResponse, PageResponse
from app.repositories.analytics import AnalyticsRepository
from app.services.analytics import AnalyticsService

router = APIRouter(tags=["analytics"])
PageLimit = Annotated[int, Query(ge=1, le=500)]
PageOffset = Annotated[int, Query(ge=0)]


def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    """Build the request-scoped analytics service dependency."""
    return AnalyticsService(AnalyticsRepository(db))


@router.get("/orders", response_model=PageResponse)
def get_orders(
    service: AnalyticsService = Depends(get_analytics_service),
    limit: PageLimit = 100,
    offset: PageOffset = 0,
) -> PageResponse:
    return PageResponse.model_validate(service.orders(limit, offset))


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    service: AnalyticsService = Depends(get_analytics_service),
) -> DashboardResponse:
    return DashboardResponse.model_validate(service.dashboard())


@router.get("/kpis", response_model=KPIResponse)
def get_kpis(
    service: AnalyticsService = Depends(get_analytics_service),
) -> KPIResponse:
    return KPIResponse.model_validate(service.kpis())


@router.get("/reviews", response_model=PageResponse)
def get_reviews(
    service: AnalyticsService = Depends(get_analytics_service),
    limit: PageLimit = 100,
    offset: PageOffset = 0,
) -> PageResponse:
    return PageResponse.model_validate(service.reviews(limit, offset))


@router.get("/products", response_model=PageResponse)
def get_products(
    service: AnalyticsService = Depends(get_analytics_service),
    limit: PageLimit = 100,
    offset: PageOffset = 0,
) -> PageResponse:
    return PageResponse.model_validate(service.products(limit, offset))


@router.get("/sellers", response_model=PageResponse)
def get_sellers(
    service: AnalyticsService = Depends(get_analytics_service),
    limit: PageLimit = 100,
    offset: PageOffset = 0,
) -> PageResponse:
    return PageResponse.model_validate(service.sellers(limit, offset))
