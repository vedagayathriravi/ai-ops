"""Streamlit interface for PDF ingestion and SOP-grounded questions."""

import streamlit as st

from core.ui import api_client, configure_page, records_frame, request_data

configure_page("SOP Assistant", "📚")
st.caption("Upload operating procedures, then ask questions grounded in their text.")

uploads = st.file_uploader(
    "SOP documents",
    type=["pdf"],
    accept_multiple_files=True,
    help="PDFs are parsed and embedded by FastAPI; originals are not persisted.",
)
if st.button("Index documents", disabled=not uploads, type="primary"):
    files = [(upload.name, upload.getvalue()) for upload in uploads]
    with st.spinner("Extracting, chunking, and embedding documents..."):
        result = request_data(lambda: api_client().upload_sops(files))
    st.success(
        f"Indexed {result['files_indexed']} files and {result['chunks_added']} chunks; "
        f"skipped {result['files_skipped']} duplicates."
    )

st.divider()
question = st.chat_input("Ask a question about the indexed SOP documents")
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Retrieving relevant SOP passages..."):
            response = request_data(lambda: api_client().ask_sop(question))
        st.markdown(response["answer"])
        with st.expander("Retrieved sources", expanded=True):
            st.dataframe(
                records_frame(response.get("sources", [])),
                use_container_width=True,
                hide_index=True,
            )
