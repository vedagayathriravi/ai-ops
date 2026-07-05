"""Seller activity page based on processed order aggregates."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, records_frame, request_data

configure_page("Sellers", "🏪")
payload = request_data(lambda: api_client().page("sellers"))
sellers = records_frame(payload.get("items", []))

if sellers.empty:
    st.info(
        "No seller dimension is available. The Olist order-items dataset must be "
        "included in ETL before seller analytics can be populated."
    )
    st.stop()

sellers["record_count"] = pd.to_numeric(sellers["record_count"], errors="coerce")
top_sellers = sellers.nlargest(20, "record_count").sort_values("record_count")
st.plotly_chart(
    px.bar(
        top_sellers,
        x="record_count",
        y="id",
        orientation="h",
        title="Top sellers by order records",
    ),
    use_container_width=True,
)
st.dataframe(sellers, use_container_width=True, hide_index=True)
