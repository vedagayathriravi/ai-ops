"""Product performance page based on review aggregates."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, records_frame, request_data

configure_page("Products", "🛍️")
payload = request_data(lambda: api_client().page("products"))
products = records_frame(payload.get("items", []))

if products.empty:
    st.info("No product dimension is available in the processed review data.")
    st.stop()

products["record_count"] = pd.to_numeric(products["record_count"], errors="coerce")
top_products = products.nlargest(20, "record_count").sort_values("record_count")
st.plotly_chart(
    px.bar(
        top_products,
        x="record_count",
        y="id",
        orientation="h",
        color="average_rating" if "average_rating" in top_products else None,
        title="Top products by review count",
    ),
    use_container_width=True,
)
st.dataframe(products, use_container_width=True, hide_index=True)
