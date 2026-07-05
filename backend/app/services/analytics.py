"""Business-facing analytics operations independent of HTTP concerns."""

from typing import Any

from app.repositories.analytics import AMAZON_TABLE, OLIST_TABLE, AnalyticsRepository


class AnalyticsService:
    """Coordinate repository queries into stable analytics API results."""

    def __init__(self, repository: AnalyticsRepository) -> None:
        self._repository = repository

    @staticmethod
    def _page(
        items: list[dict[str, Any]], total: int, limit: int, offset: int
    ) -> dict[str, Any]:
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    def orders(self, limit: int, offset: int) -> dict[str, Any]:
        items, total = self._repository.list_rows(
            OLIST_TABLE,
            limit,
            offset,
            ("order_purchase_timestamp", "order_id"),
        )
        return self._page(items, total, limit, offset)

    def reviews(self, limit: int, offset: int) -> dict[str, Any]:
        items, total = self._repository.list_rows(
            AMAZON_TABLE,
            limit,
            offset,
            ("unixReviewTime", "review_date", "reviewTime", "review_id"),
        )
        return self._page(items, total, limit, offset)

    def products(self, limit: int, offset: int) -> dict[str, Any]:
        items, total = self._repository.list_dimension(
            AMAZON_TABLE,
            ("product_id", "asin"),
            ("rating", "overall", "star_rating"),
            limit,
            offset,
        )
        return self._page(items, total, limit, offset)

    def sellers(self, limit: int, offset: int) -> dict[str, Any]:
        items, total = self._repository.list_dimension(
            OLIST_TABLE,
            ("seller_id",),
            (),
            limit,
            offset,
        )
        return self._page(items, total, limit, offset)

    def kpis(self) -> dict[str, int | float | None]:
        order_metrics = self._repository.order_kpis()
        review_metrics = self._repository.review_kpis()
        return {**order_metrics, **review_metrics}

    def dashboard(self) -> dict[str, Any]:
        recent_orders, _ = self._repository.list_rows(
            OLIST_TABLE, 5, 0, ("order_purchase_timestamp", "order_id")
        )
        recent_reviews, _ = self._repository.list_rows(
            AMAZON_TABLE, 5, 0, ("unixReviewTime", "review_date", "reviewTime")
        )
        return {
            "kpis": self.kpis(),
            "recent_orders": recent_orders,
            "recent_reviews": recent_reviews,
        }
