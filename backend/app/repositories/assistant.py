"""Read-only schema discovery and SQL execution for the AI assistant."""

from typing import Any

import sqlglot
from sqlalchemy import Engine, inspect, text
from sqlglot import expressions as exp

from app.repositories.analytics import AMAZON_TABLE, OLIST_TABLE

ALLOWED_TABLES = frozenset({OLIST_TABLE, AMAZON_TABLE})
FORBIDDEN_NODE_NAMES = frozenset(
    {
        "alter",
        "command",
        "commit",
        "copy",
        "create",
        "delete",
        "drop",
        "execute",
        "grant",
        "insert",
        "merge",
        "revoke",
        "rollback",
        "transaction",
        "truncate",
        "update",
    }
)


class UnsafeSQL(ValueError):
    """Raised when generated SQL violates the assistant execution policy."""


class AssistantRepository:
    """Expose only approved analytics schema and bounded read-only execution."""

    def __init__(self, engine: Engine, max_rows: int, timeout_ms: int) -> None:
        self._engine = engine
        self._max_rows = max_rows
        self._timeout_ms = timeout_ms

    def schema_context(self) -> str:
        """Return table and column metadata without exposing unrelated schemas."""
        inspector = inspect(self._engine)
        definitions: list[str] = []
        for table in sorted(ALLOWED_TABLES):
            if not inspector.has_table(table):
                continue
            columns = inspector.get_columns(table)
            rendered = ", ".join(
                f'{column["name"]} {column["type"]}' for column in columns
            )
            definitions.append(f"TABLE {table} ({rendered})")
        if not definitions:
            raise RuntimeError("No processed analytics tables are available")
        return "\n".join(definitions)

    def validate_sql(self, sql: str) -> str:
        """Accept one read-only PostgreSQL query over allowlisted tables."""
        try:
            statements = sqlglot.parse(sql, read="postgres")
        except sqlglot.errors.ParseError as exc:
            raise UnsafeSQL("GPT generated invalid PostgreSQL") from exc
        if len(statements) != 1 or not isinstance(statements[0], exp.Query):
            raise UnsafeSQL("Only one SELECT query is allowed")

        statement = statements[0]
        if any(
            node.__class__.__name__.lower() in FORBIDDEN_NODE_NAMES
            for node in statement.walk()
        ):
            raise UnsafeSQL("Data modification and administrative SQL are forbidden")

        cte_names = {cte.alias_or_name for cte in statement.find_all(exp.CTE)}
        referenced_tables = {
            table.name
            for table in statement.find_all(exp.Table)
            if table.name not in cte_names
        }
        if not referenced_tables or not referenced_tables.issubset(ALLOWED_TABLES):
            raise UnsafeSQL("SQL references a table outside the analytics allowlist")
        return statement.sql(dialect="postgres")

    def execute(self, sql: str) -> list[dict[str, Any]]:
        """Execute validated SQL with database-enforced read-only limits."""
        safe_sql = self.validate_sql(sql)
        bounded_sql = (
            f"SELECT * FROM ({safe_sql}) AS assistant_result LIMIT :assistant_limit"
        )
        with self._engine.connect() as connection:
            with connection.begin():
                connection.execute(text("SET TRANSACTION READ ONLY"))
                connection.execute(
                    text("SELECT set_config('statement_timeout', :timeout_ms, true)"),
                    {"timeout_ms": str(self._timeout_ms)},
                )
                rows = connection.execute(
                    text(bounded_sql), {"assistant_limit": self._max_rows}
                ).mappings().all()
        return [dict(row) for row in rows]
