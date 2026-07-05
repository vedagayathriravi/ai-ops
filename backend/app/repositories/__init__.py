"""Repository package isolating database access from application services."""

from app.repositories.analytics import AnalyticsRepository

__all__ = ["AnalyticsRepository"]
