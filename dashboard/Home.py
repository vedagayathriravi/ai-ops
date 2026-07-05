"""Streamlit home page summarizing platform health and recent activity."""

import streamlit as st

from core.ui import configure_page, records_frame, request_data, show_kpi_cards
from core.ui import api_client

configure_page("Home", "🏠")
st.caption("Operational analytics from the FastAPI service and processed datasets.")

data = request_data(api_client().dashboard)
show_kpi_cards(data["kpis"])

orders_column, reviews_column = st.columns(2)
with orders_column:
    st.subheader("Recent orders")
    orders = records_frame(data.get("recent_orders", []))
    st.dataframe(orders, use_container_width=True, hide_index=True)

with reviews_column:
    st.subheader("Recent reviews")
    reviews = records_frame(data.get("recent_reviews", []))
    st.dataframe(reviews, use_container_width=True, hide_index=True)
