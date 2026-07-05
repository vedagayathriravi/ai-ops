"""Read-only data extraction for anomaly feature engineering."""

from typing import Any

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.repositories.analytics import AMAZON_TABLE, OLIST_TABLE


class AnomalyRepository:
    """Load bounded, relevant columns from processed analytics tables."""

    def __init__(self, session: Session, max_rows: int) -> None:
        self._session = session
        self._max_rows = max_rows

    def _columns(self, table: str) -> set[str]:
        inspector = inspect(self._session.get_bind())
        if not inspector.has_table(table):
            return set()
        return {column["name"] for column in inspector.get_columns(table)}

    def _quoted(self, identifier: str) -> str:
        return self._session.get_bind().dialect.identifier_preparer.quote(identifier)

    def _fetch(
        self,
        table: str,
        candidates: tuple[str, ...],
        timestamp_candidates: tuple[str, ...],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        available = self._columns(table)
        selected = [column for column in candidates if column in available]
        if not selected:
            return [], available
        timestamp = next(
            (column for column in timestamp_candidates if column in selected), None
        )
        order_clause = (
            f" ORDER BY {self._quoted(timestamp)} DESC NULLS LAST" if timestamp else ""
        )
        projection = ", ".join(self._quoted(column) for column in selected)
        rows = self._session.execute(
            text(
                f"SELECT {projection} FROM {self._quoted(table)}{order_clause} "
                "LIMIT :max_rows"
            ),
            {"max_rows": self._max_rows},
        ).mappings().all()
        return [dict(row) for row in rows], available

    def orders(self) -> tuple[list[dict[str, Any]], set[str]]:
        """Load order fields needed by delivery, revenue, seller, and return models."""
        return self._fetch(
            OLIST_TABLE,
            (
                "order_purchase_timestamp",
                "order_id",
                "delivery_days",
                "delay_days",
                "is_late",
                "order_status",
                "seller_id",
                "revenue",
                "payment_value",
                "total_amount",
                "price",
            ),
            ("order_purchase_timestamp",),
        )

    def reviews(self) -> tuple[list[dict[str, Any]], set[str]]:
        """Load review timestamps and ratings across supported Amazon schemas."""
        return self._fetch(
            AMAZON_TABLE,
            (
                "unixReviewTime",
                "review_date",
                "reviewTime",
                "review_timestamp",
                "rating",
                "overall",
                "star_rating",
            ),
            ("unixReviewTime", "review_date", "reviewTime", "review_timestamp"),
        )
