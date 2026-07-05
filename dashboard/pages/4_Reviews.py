"""Customer review analysis page with rating distribution and recent records."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, first_column, records_frame, request_data

configure_page("Reviews", "⭐")
payload = request_data(lambda: api_client().page("reviews"))
reviews = records_frame(payload.get("items", []))
st.caption(f"Showing {len(reviews):,} of {payload.get('total', 0):,} reviews")

if reviews.empty:
    st.info("No review records are available.")
    st.stop()

rating_column = first_column(reviews, ("rating", "overall", "star_rating"))
if rating_column:
    reviews[rating_column] = pd.to_numeric(reviews[rating_column], errors="coerce")
    counts = reviews[rating_column].value_counts().sort_index().reset_index()
    counts.columns = ["rating", "reviews"]
    st.plotly_chart(
        px.bar(counts, x="rating", y="reviews", title="Rating distribution"),
        use_container_width=True,
    )
else:
    st.info("A recognized rating column is not present.")

st.subheader("Review records")
st.dataframe(reviews, use_container_width=True, hide_index=True)
