"""Executive report generation and decision-support dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.ui import api_client, configure_page, request_data, show_kpi_cards

configure_page("Executive Intelligence", "📈")
st.caption("GPT synthesis grounded in KPIs, reviews, anomalies, and SOP evidence.")

report_label = st.selectbox(
    "Report",
    ("Weekly", "Monthly", "Root cause analysis", "Recommendations", "Risk assessment"),
)
question = None
if report_label == "Root cause analysis":
    question = st.text_input(
        "Executive question", placeholder="Why did delivery delays increase?"
    )

generate = st.button(
    "Generate report",
    type="primary",
    disabled=report_label == "Root cause analysis" and not question,
)
if generate:
    with st.spinner("Combining operational evidence and generating the report..."):
        if report_label == "Root cause analysis":
            report = request_data(lambda: api_client().root_cause(question or ""))
        else:
            report_type = {
                "Weekly": "weekly",
                "Monthly": "monthly",
                "Recommendations": "recommendations",
                "Risk assessment": "risks",
            }[report_label]
            report = request_data(lambda: api_client().executive_report(report_type))
    st.session_state["executive_report"] = report

report = st.session_state.get("executive_report")
if report:
    st.caption(
        f"Period: {report['period_start']} through {report['period_end']} · "
        f"Generated: {report['generated_at']}"
    )
    show_kpi_cards(report.get("kpis", {}))
    st.subheader("Executive summary")
    st.write(report["executive_summary"])

    left, right = st.columns(2)
    with left:
        st.subheader("Performance highlights")
        for item in report.get("performance_highlights", []):
            st.markdown(f"- {item}")
    with right:
        st.subheader("Customer voice")
        for item in report.get("customer_voice", []):
            st.markdown(f"- {item}")

    st.subheader("Root causes")
    for cause in report.get("root_causes", []):
        with st.expander(f"{cause['title']} · {cause['confidence']} confidence"):
            st.write(cause["analysis"])
            st.markdown("**Evidence**")
            for evidence in cause["evidence"]:
                st.markdown(f"- {evidence}")

    st.subheader("Recommendations")
    recommendations = pd.DataFrame.from_records(report.get("recommendations", []))
    st.dataframe(recommendations, use_container_width=True, hide_index=True)

    st.subheader("Risk assessment")
    risks = pd.DataFrame.from_records(report.get("risks", []))
    if not risks.empty:
        severity = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        risks["likelihood_score"] = risks["likelihood"].map(severity)
        risks["impact_score"] = risks["impact"].map(severity)
        st.plotly_chart(
            px.scatter(
                risks,
                x="likelihood_score",
                y="impact_score",
                color="impact",
                hover_name="category",
                hover_data=["description", "mitigation"],
                title="Risk matrix",
            ),
            use_container_width=True,
        )
        st.dataframe(risks.drop(columns=["likelihood_score", "impact_score"]), use_container_width=True, hide_index=True)

    if report.get("data_gaps"):
        with st.expander("Data gaps", expanded=True):
            for gap in report["data_gaps"]:
                st.warning(gap)
