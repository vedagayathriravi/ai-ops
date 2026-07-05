"""Conversational interface for auditable GPT-generated analytics queries."""

import streamlit as st

from core.ui import api_client, configure_page, records_frame, request_data

configure_page("AI Assistant", "🤖")
st.caption(
    "Ask operational questions. Every answer includes the executed SQL and results."
)

with st.expander("Example questions"):
    st.markdown(
        "- Why did delivery delays increase?\n"
        "- Show top delayed sellers.\n"
        "- Summarize customer complaints."
    )

question = st.chat_input("Ask a question about orders, delivery, reviews, or sellers")
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Planning and running a read-only query..."):
            answer = request_data(lambda: api_client().ask(question))
        st.markdown(answer["business_explanation"])
        st.subheader("SQL")
        st.code(answer["sql"], language="sql")
        st.subheader("Results")
        st.dataframe(
            records_frame(answer.get("results", [])),
            use_container_width=True,
            hide_index=True,
        )
