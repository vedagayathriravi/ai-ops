"""Operational anomaly dashboard powered by backend Isolation Forest models."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, records_frame, request_data

configure_page("Anomaly Detection", "🚨")
st.caption("Isolation Forest outliers over daily metrics and seller aggregates.")

labels = {
    "All categories": None,
    "Delivery spikes": "delivery_spikes",
    "Revenue anomalies": "revenue_anomalies",
    "Rating drops": "rating_drops",
    "Seller issues": "seller_issues",
    "Return spikes": "return_spikes",
}
selection = st.selectbox("Detector", labels)
payload = request_data(lambda: api_client().anomalies(labels[selection]))
categories = payload.get("categories", [])

for category in categories:
    title = category["name"].replace("_", " ").title()
    st.subheader(title)
    if not category["available"]:
        st.info(category.get("reason") or "Required source data is unavailable.")
        continue

    left, right = st.columns(2)
    left.metric("Observations modeled", category["observations"])
    right.metric("Anomalies detected", len(category["anomalies"]))
    anomalies = records_frame(category["anomalies"])
    if anomalies.empty:
        st.success("No directional business anomalies were detected.")
        continue

    anomalies["value"] = pd.to_numeric(anomalies["value"], errors="coerce")
    anomalies["anomaly_score"] = pd.to_numeric(
        anomalies["anomaly_score"], errors="coerce"
    )
    figure = px.bar(
        anomalies.sort_values("anomaly_score"),
        x="label",
        y="value",
        color="anomaly_score",
        hover_data=["metric", "details"],
        title=f"{title}: detected outliers",
        color_continuous_scale="Reds",
    )
    st.plotly_chart(figure, use_container_width=True)
    st.dataframe(anomalies, use_container_width=True, hide_index=True)
