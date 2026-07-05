"""Period-bounded KPI and customer-review evidence for executive reports."""

from datetime import datetime
from typing import Any

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.repositories.analytics import AMAZON_TABLE, OLIST_TABLE


class ExecutiveRepository:
    """Aggregate factual executive evidence without LLM interpretation."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def _columns(self, table: str) -> set[str]:
        inspector = inspect(self._session.get_bind())
        if not inspector.has_table(table):
            return set()
        return {column["name"] for column in inspector.get_columns(table)}

    def _quoted(self, identifier: str) -> str:
        return self._session.get_bind().dialect.identifier_preparer.quote(identifier)

    @staticmethod
    def _first(columns: set[str], candidates: tuple[str, ...]) -> str | None:
        return next((column for column in candidates if column in columns), None)

    def snapshot(self, start: datetime, end: datetime) -> dict[str, Any]:
        """Build KPI, review, and data-availability evidence for one period."""
        kpis: dict[str, Any] = {}
        reviews: list[dict[str, Any]] = []
        gaps: list[str] = []

        order_columns = self._columns(OLIST_TABLE)
        order_time = self._first(order_columns, ("order_purchase_timestamp",))
        if not order_columns or order_time is None:
            gaps.append("Period-bounded order data is unavailable")
        else:
            delivered = (
                "COUNT(*) FILTER (WHERE order_status = 'delivered')"
                if "order_status" in order_columns
                else "NULL"
            )
            late = (
                "COUNT(*) FILTER (WHERE is_late IS TRUE)"
                if "is_late" in order_columns
                else "NULL"
            )
            delivery = "AVG(delivery_days)" if "delivery_days" in order_columns else "NULL"
            amount = self._first(
                order_columns, ("revenue", "payment_value", "total_amount", "price")
            )
            revenue = f"SUM({self._quoted(amount)})" if amount else "NULL"
            row = self._session.execute(
                text(
                    f"SELECT COUNT(*) AS total_orders, {delivered} AS delivered_orders, "
                    f"{late} AS late_orders, {delivery} AS average_delivery_days, "
                    f"{revenue} AS revenue FROM {self._quoted(OLIST_TABLE)} "
                    f"WHERE {self._quoted(order_time)} >= :start "
                    f"AND {self._quoted(order_time)} < :end"
                ),
                {"start": start, "end": end},
            ).mappings().one()
            kpis.update(dict(row))
            if amount is None:
                gaps.append("Revenue is unavailable because no monetary order field exists")

        review_columns = self._columns(AMAZON_TABLE)
        review_time = self._first(
            review_columns,
            ("unixReviewTime", "review_date", "reviewTime", "review_timestamp"),
        )
        rating = self._first(review_columns, ("rating", "overall", "star_rating"))
        review_text = self._first(
            review_columns, ("review_content", "review_body", "reviewText", "summary")
        )
        if not review_columns or review_time is None:
            gaps.append("Period-bounded customer review data is unavailable")
        else:
            average = f"AVG({self._quoted(rating)})" if rating else "NULL"
            row = self._session.execute(
                text(
                    f"SELECT COUNT(*) AS total_reviews, {average} AS average_rating "
                    f"FROM {self._quoted(AMAZON_TABLE)} "
                    f"WHERE {self._quoted(review_time)} >= :start "
                    f"AND {self._quoted(review_time)} < :end"
                ),
                {"start": start, "end": end},
            ).mappings().one()
            kpis.update(dict(row))
            if review_text:
                projection = f"{self._quoted(review_text)} AS review_text"
                if rating:
                    projection += f", {self._quoted(rating)} AS rating"
                order = self._quoted(rating) if rating else self._quoted(review_time)
                direction = "ASC NULLS LAST" if rating else "DESC NULLS LAST"
                rows = self._session.execute(
                    text(
                        f"SELECT {projection} FROM {self._quoted(AMAZON_TABLE)} "
                        f"WHERE {self._quoted(review_time)} >= :start "
                        f"AND {self._quoted(review_time)} < :end "
                        f"AND {self._quoted(review_text)} IS NOT NULL "
                        f"ORDER BY {order} {direction} LIMIT 30"
                    ),
                    {"start": start, "end": end},
                ).mappings().all()
                reviews = [dict(row) for row in rows]
            else:
                gaps.append("Review text is unavailable for customer complaint analysis")

        return {"kpis": kpis, "reviews": reviews, "data_gaps": gaps}
