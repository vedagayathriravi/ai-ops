"""Reusable Streamlit rendering and data-normalization helpers."""

from collections.abc import Iterable
from typing import Any

import pandas as pd
import streamlit as st

from core.api_client import APIError, AnalyticsAPIClient
from core.config import settings


@st.cache_resource
def api_client() -> AnalyticsAPIClient:
    """Share one pooled HTTP client across Streamlit reruns."""
    return AnalyticsAPIClient(settings.api_base_url, settings.api_timeout_seconds)


def configure_page(title: str, icon: str) -> None:
    """Apply consistent wide-page metadata and heading."""
    st.set_page_config(page_title=f"{title} | AI Operations", page_icon=icon, layout="wide")
    st.title(f"{icon} {title}")


def request_data(call: Any) -> dict[str, Any]:
    """Render a controlled backend error and stop the current page."""
    try:
        return call()
    except APIError as exc:
        st.error(str(exc))
        st.info("Confirm that FastAPI and PostgreSQL are running and ETL has completed.")
        st.stop()


def records_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert API records into a DataFrame without mutating the response."""
    return pd.DataFrame.from_records(records)


def first_column(frame: pd.DataFrame, candidates: Iterable[str]) -> str | None:
    """Return the first supported column from a schema variant."""
    return next((column for column in candidates if column in frame.columns), None)


def show_kpi_cards(kpis: dict[str, Any]) -> None:
    """Render the common operational KPI summary."""
    cards = (
        ("Orders", kpis.get("total_orders")),
        ("Delivered", kpis.get("delivered_orders")),
        ("Late", kpis.get("late_orders")),
        ("Avg. delivery days", kpis.get("average_delivery_days")),
        ("Reviews", kpis.get("total_reviews")),
        ("Avg. rating", kpis.get("average_rating")),
    )
    for column, (label, value) in zip(st.columns(6), cards, strict=True):
        display = "N/A" if value is None else value
        if isinstance(display, float):
            display = f"{display:,.2f}"
        column.metric(label, display)
