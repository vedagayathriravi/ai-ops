"""Revenue analysis derived from monetary fields exposed by the orders API."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, first_column, records_frame, request_data

configure_page("Revenue", "💰")
payload = request_data(lambda: api_client().page("orders"))
orders = records_frame(payload.get("items", []))
amount_column = first_column(orders, ("revenue", "payment_value", "total_amount", "price"))

if amount_column is None:
    st.warning(
        "Revenue cannot be calculated because the processed orders table has no "
        "recognized monetary field. Load payment or order-item data to enable this page."
    )
    st.stop()

orders[amount_column] = pd.to_numeric(orders[amount_column], errors="coerce")
st.metric("Revenue in loaded page", f"{orders[amount_column].sum():,.2f}")

timestamp_column = first_column(
    orders, ("order_purchase_timestamp", "purchase_timestamp", "created_at")
)
if timestamp_column:
    orders[timestamp_column] = pd.to_datetime(orders[timestamp_column], errors="coerce", utc=True)
    daily = (
        orders.dropna(subset=[timestamp_column])
        .assign(date=lambda frame: frame[timestamp_column].dt.date)
        .groupby("date", as_index=False)[amount_column]
        .sum()
    )
    st.plotly_chart(
        px.line(daily, x="date", y=amount_column, markers=True, title="Revenue over time"),
        use_container_width=True,
    )
else:
    st.info("A purchase timestamp is required for the revenue trend.")
