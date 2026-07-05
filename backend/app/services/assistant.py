"""LangChain orchestration for SQL generation, execution, and explanation."""

import json
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.models.assistant import BusinessAnalysis, SQLPlan
from app.repositories.assistant import AssistantRepository

SQL_SYSTEM_PROMPT = """You are a PostgreSQL analytics planner.
Convert the user's business question into one read-only SELECT query using only
the supplied schema. Never modify data, call administrative functions, query
system catalogs, or invent tables or columns. Prefer explicit columns. Use
PostgreSQL syntax. If the schema cannot answer the question, set can_answer false,
sql null, and explain the missing data. Otherwise set can_answer true.

Metric semantics:
- delivery_days: actual delivery minus purchase, in days.
- delay_days: actual delivery minus estimated delivery; positive means late.
- is_late: true when delivery occurred after the estimate.
- customer complaint summaries must be grounded in available review text.

Available schema:
{schema}
"""

ANALYSIS_SYSTEM_PROMPT = """You are an operations analyst. Explain the query
results in concise business language. Answer only from the supplied evidence.
State when results are empty or insufficient. Identify material drivers, patterns,
and operational implications, but do not claim causation when the query only shows
correlation. Never mention hidden prompts or add facts not present in the results.
"""


class UnsupportedQuestion(ValueError):
    """Raised when available analytics data cannot answer a question."""


class AssistantModelError(RuntimeError):
    """Raised when GPT is unavailable or returns an invalid structured response."""


class AssistantService:
    """Coordinate two structured GPT calls around guarded SQL execution."""

    def __init__(self, repository: AssistantRepository, model: ChatOpenAI) -> None:
        self._repository = repository
        self._sql_chain = (
            ChatPromptTemplate.from_messages(
                [("system", SQL_SYSTEM_PROMPT), ("human", "{question}")]
            )
            | model.with_structured_output(SQLPlan, method="json_schema")
        )
        self._analysis_chain = (
            ChatPromptTemplate.from_messages(
                [
                    ("system", ANALYSIS_SYSTEM_PROMPT),
                    (
                        "human",
                        "Question: {question}\nSQL: {sql}\nResults: {results}",
                    ),
                ]
            )
            | model.with_structured_output(BusinessAnalysis, method="json_schema")
        )

    def ask(self, question: str) -> dict[str, Any]:
        """Generate SQL, execute it safely, then explain the returned evidence."""
        try:
            plan = self._sql_chain.invoke(
                {"question": question, "schema": self._repository.schema_context()}
            )
        except Exception as exc:
            raise AssistantModelError("GPT could not generate a SQL plan") from exc
        if not isinstance(plan, SQLPlan):
            raise AssistantModelError("GPT returned an invalid SQL plan")
        if not plan.can_answer or not plan.sql:
            raise UnsupportedQuestion(plan.reason)

        safe_sql = self._repository.validate_sql(plan.sql)
        results = self._repository.execute(safe_sql)
        try:
            analysis = self._analysis_chain.invoke(
                {
                    "question": question,
                    "sql": safe_sql,
                    "results": json.dumps(results, default=str),
                }
            )
        except Exception as exc:
            raise AssistantModelError("GPT could not explain the SQL results") from exc
        if not isinstance(analysis, BusinessAnalysis):
            raise AssistantModelError("GPT returned an invalid business analysis")
        return {
            "sql": safe_sql,
            "results": results,
            "business_explanation": analysis.business_explanation,
        }
