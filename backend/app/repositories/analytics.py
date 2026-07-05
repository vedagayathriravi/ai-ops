"""Read-only SQLAlchemy repository for processed analytics datasets."""

from typing import Any

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.repositories.exceptions import AnalyticsDataUnavailable

OLIST_TABLE = "olist_orders_processed"
AMAZON_TABLE = "amazon_reviews_processed"


class AnalyticsRepository:
    """Execute read-only analytics queries against processed PostgreSQL tables."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def _columns(self, table: str) -> set[str]:
        inspector = inspect(self._session.get_bind())
        if not inspector.has_table(table):
            raise AnalyticsDataUnavailable(
                f"Analytics table '{table}' is unavailable; run the ETL pipeline"
            )
        return {column["name"] for column in inspector.get_columns(table)}

    def _quoted(self, identifier: str) -> str:
        """Quote a discovered identifier using the active SQL dialect."""
        return self._session.get_bind().dialect.identifier_preparer.quote(identifier)

    @staticmethod
    def _first_available(columns: set[str], candidates: tuple[str, ...]) -> str | None:
        return next((candidate for candidate in candidates if candidate in columns), None)

    def list_rows(
        self,
        table: str,
        limit: int,
        offset: int,
        order_candidates: tuple[str, ...],
    ) -> tuple[list[dict[str, Any]], int]:
        """Return one page and total count from a known analytics table."""
        columns = self._columns(table)
        order_column = self._first_available(columns, order_candidates)
        order_clause = (
            f" ORDER BY {self._quoted(order_column)} DESC NULLS LAST"
            if order_column
            else ""
        )
        table_name = self._quoted(table)
        rows = self._session.execute(
            text(
                f"SELECT * FROM {table_name}{order_clause} "
                "LIMIT :limit OFFSET :offset"
            ),
            {"limit": limit, "offset": offset},
        ).mappings().all()
        total = self._session.execute(
            text(f"SELECT COUNT(*) FROM {table_name}")
        ).scalar_one()
        return [dict(row) for row in rows], int(total)

    def order_kpis(self) -> dict[str, int | float | None]:
        """Aggregate operational delivery metrics from processed orders."""
        columns = self._columns(OLIST_TABLE)
        delivered_expression = (
            "COUNT(*) FILTER (WHERE order_status = 'delivered')"
            if "order_status" in columns
            else "NULL"
        )
        late_expression = (
            "COUNT(*) FILTER (WHERE is_late IS TRUE)"
            if "is_late" in columns
            else "NULL"
        )
        average_expression = (
            "AVG(delivery_days)" if "delivery_days" in columns else "NULL"
        )
        row = self._session.execute(
            text(
                f"SELECT COUNT(*) AS total_orders, "
                f"{delivered_expression} AS delivered_orders, "
                f"{late_expression} AS late_orders, "
                f"{average_expression} AS average_delivery_days "
                f"FROM {self._quoted(OLIST_TABLE)}"
            )
        ).mappings().one()
        return dict(row)

    def review_kpis(self) -> dict[str, int | float | None]:
        """Aggregate review count and rating from the detected Amazon schema."""
        columns = self._columns(AMAZON_TABLE)
        rating = self._first_available(columns, ("overall", "star_rating", "rating"))
        average_expression = f"AVG({self._quoted(rating)})" if rating else "NULL"
        row = self._session.execute(
            text(
                f"SELECT COUNT(*) AS total_reviews, "
                f"{average_expression} AS average_rating "
                f"FROM {self._quoted(AMAZON_TABLE)}"
            )
        ).mappings().one()
        return dict(row)

    def list_dimension(
        self,
        table: str,
        identifier_candidates: tuple[str, ...],
        rating_candidates: tuple[str, ...],
        limit: int,
        offset: int,
    ) -> tuple[list[dict[str, Any]], int]:
        """Aggregate records by a discovered product or seller identifier."""
        columns = self._columns(table)
        identifier = self._first_available(columns, identifier_candidates)
        if identifier is None:
            return [], 0

        identifier_name = self._quoted(identifier)
        rating = self._first_available(columns, rating_candidates)
        average_expression = (
            f"AVG({self._quoted(rating)})" if rating else "NULL"
        )
        table_name = self._quoted(table)
        rows = self._session.execute(
            text(
                f"SELECT {identifier_name} AS id, COUNT(*) AS record_count, "
                f"{average_expression} AS average_rating "
                f"FROM {table_name} WHERE {identifier_name} IS NOT NULL "
                f"GROUP BY {identifier_name} ORDER BY record_count DESC "
                "LIMIT :limit OFFSET :offset"
            ),
            {"limit": limit, "offset": offset},
        ).mappings().all()
        total = self._session.execute(
            text(
                f"SELECT COUNT(DISTINCT {identifier_name}) FROM {table_name} "
                f"WHERE {identifier_name} IS NOT NULL"
            )
        ).scalar_one()
        return [dict(row) for row in rows], int(total)
