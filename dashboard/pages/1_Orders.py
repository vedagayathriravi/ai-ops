"""Orders analysis page with status and delivery performance charts."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, records_frame, request_data

configure_page("Orders", "📦")
payload = request_data(lambda: api_client().page("orders"))
orders = records_frame(payload.get("items", []))
st.caption(f"Showing {len(orders):,} of {payload.get('total', 0):,} orders")

if orders.empty:
    st.info("No order records are available.")
    st.stop()

left, right = st.columns(2)
if "order_status" in orders:
    statuses = orders["order_status"].fillna("unknown").value_counts().reset_index()
    statuses.columns = ["status", "orders"]
    left.plotly_chart(
        px.pie(statuses, names="status", values="orders", title="Order status"),
        use_container_width=True,
    )
else:
    left.info("Order status is not present in the processed dataset.")

if "delivery_days" in orders:
    orders["delivery_days"] = pd.to_numeric(orders["delivery_days"], errors="coerce")
    right.plotly_chart(
        px.histogram(orders, x="delivery_days", nbins=30, title="Delivery duration"),
        use_container_width=True,
    )
else:
    right.info("Delivery duration is not present in the processed dataset.")

st.subheader("Order records")
st.dataframe(orders, use_container_width=True, hide_index=True)
