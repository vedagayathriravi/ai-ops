"""KPI page presenting operational metrics as Plotly indicators."""

import plotly.graph_objects as go
import streamlit as st

from core.ui import api_client, configure_page, request_data, show_kpi_cards

configure_page("KPIs", "🎯")
kpis = request_data(api_client().kpis)
show_kpi_cards(kpis)

figures = (
    ("Delivered orders", kpis.get("delivered_orders")),
    ("Late orders", kpis.get("late_orders")),
    ("Average delivery days", kpis.get("average_delivery_days")),
    ("Average review rating", kpis.get("average_rating")),
)
for column, (title, value) in zip(st.columns(4), figures, strict=True):
    if value is None:
        column.info(f"{title} is unavailable.")
        continue
    figure = go.Figure(go.Indicator(mode="number", value=value, title={"text": title}))
    figure.update_layout(height=250, margin=dict(l=20, r=20, t=60, b=20))
    column.plotly_chart(figure, use_container_width=True)
