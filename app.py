import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

from agents.data_agent import DataAgent
from agents.model_agent import ModelAgent
from agents.insight_agent import InsightAgent
from core.query_tools import get_brand_sales, get_brand_roi
from core.demo_mode import (
    DEMO_MODE,
    demo_answer,
    demo_model_request,
    demo_prepare_data,
)

st.set_page_config(
    page_title="MediaIQ",
    page_icon="📊",
    layout="wide"
)

st.markdown(
    """
    <div style="display:flex; align-items:center; gap:12px;">
      <div style="width:44px;height:44px;border-radius:12px;background:#6750A4;
                  display:flex;align-items:center;justify-content:center;color:white;font-size:24px;">M</div>
      <div><h1 style="margin:0;">MediaIQ</h1>
      <p style="margin:0;color:#65758b;">Agent-powered Marketing Mix Modeling & ROI Intelligence</p></div>
    </div>
    """,
    unsafe_allow_html=True
)

execution_log = []
def log_event(message):
    execution_log.insert(0, f"{datetime.now().strftime('%H:%M:%S')}  {message}")

data_agent = DataAgent()
model_agent = ModelAgent()
insight_agent = InsightAgent()

tab1, tab2, tab3, tab4 = st.tabs([
    "Data Agent",
    "MMM Model Agent",
    "Business Insights",
    "Model Results"
])

brand_filter = st.sidebar.selectbox(
    "Brand",
    ["All Brands", "FreshGlow", "NutriBite", "PureWash"]
)

try:
    analytical = pd.read_csv("data/processed/analytical_dataset.csv")
    analytical["Date"] = pd.to_datetime(analytical["Date"])
except Exception:
    analytical = pd.DataFrame()

if not analytical.empty:
    min_date = analytical["Date"].min().date()
    max_date = analytical["Date"].max().date()
    date_range = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
else:
    date_range = None

filtered = analytical
if not filtered.empty:
    if brand_filter != "All Brands":
        filtered = filtered[filtered["Brand"] == brand_filter]
    if isinstance(date_range, tuple) and len(date_range) == 2:
        filtered = filtered[
            (filtered["Date"].dt.date >= date_range[0])
            & (filtered["Date"].dt.date <= date_range[1])
        ]

if not filtered.empty:
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Revenue", f"₹{filtered['Revenue'].sum()/100000:.1f}L")
    kpi2.metric("Media spend", f"₹{filtered['Spend'].sum()/100000:.1f}L")
    kpi3.metric("Units", f"{filtered['Units'].sum():,.0f}")
    kpi4.metric("Weekly periods", f"{filtered['Date'].nunique()}")

with tab1:

    st.header("Data Engineering Agent")

    st.write(
        "Upload and prepare marketing datasets."
    )

    if st.button("Run Data Agent"):

        with st.spinner("Processing data..."):
            if DEMO_MODE:
                result = demo_prepare_data()
            else:
                result = data_agent.run()
            log_event("Data Agent generated the analytical dataset")

            st.success("Dataset generated!")

            st.dataframe(result.head(20))

            st.metric(
                "Dataset rows",
                len(result)
            )

with tab2:

    st.header("MMM Model Development")

    brand = st.selectbox(
        "Select Brand",
        ["FreshGlow", "NutriBite", "PureWash"]
    )

    if st.button("Train MMM"):

        with st.spinner("Training model..."):

            result = model_agent.run_model(brand)
            log_event(f"MMM trained for {brand}")

            st.metric(
                "WAPE",
                f"{result['wape']:.2%}"
            )

            st.metric(
                "R-squared",
                f"{result['r2']:.3f}"
            )

            st.write("Model coefficients")

            st.json(result["coefficients"])

            actual_vs_predicted = pd.DataFrame({
                "Date": result["actual"].index,
                "Actual": result["actual"].values,
                "Predicted": result["predicted"]
            })
            fig = px.line(
                actual_vs_predicted,
                x="Date",
                y=["Actual", "Predicted"],
                title="Actual vs Predicted Sales",
                template="plotly_white"
            )
            st.plotly_chart(fig, use_container_width=True)

    business_request = st.text_input(
        "Business intuition / model change request"
    )

    if st.button("Investigate Request"):
        if DEMO_MODE:
            result = demo_model_request(brand, business_request)
        else:
            result = model_agent.business_iteration(
                brand,
                business_request
            )
        log_event(f"Business experiment investigated for {brand}")

        st.write(result)

with tab3:

    st.header("Ask MediaIQ")

    question = st.text_input(
        "Ask a marketing analytics question"
    )

    if st.button("Ask Agent"):

        with st.spinner("Analyzing..."):
            if DEMO_MODE:
                result = demo_answer(question)
            else:
                result = insight_agent.answer(question)
            log_event("Insight Agent answered a business question")

            if isinstance(result, dict):

                st.write(result["answer"])

                data = result.get("data")
                if isinstance(data, pd.DataFrame) and not data.empty:
                    st.dataframe(data)

                    if result.get("intent") == "SALES" and "Brand" in data.columns:
                        sales_fig = px.line(
                            analytical[
                                analytical["Brand"] == data.iloc[0]["Brand"]
                            ],
                            x="Date",
                            y="Revenue",
                            title=f"{data.iloc[0]['Brand']} Weekly Revenue",
                            template="plotly_white",
                        )
                        st.plotly_chart(sales_fig, use_container_width=True)

            else:

                st.write(result)

with tab4:

    st.header("Model Results")

    try:
        roi = get_brand_roi(brand_filter if brand_filter != "All Brands" else "FreshGlow")
        approved = not roi.empty
        st.success("Approved model" if approved else "Model awaiting approval")

        if not roi.empty:
            contribution_fig = px.bar(
                roi,
                x="channel",
                y="contribution",
                title="Estimated Media Contribution",
                template="plotly_white"
            )
            st.plotly_chart(contribution_fig, use_container_width=True)

            roi_fig = px.bar(
                roi,
                x="channel",
                y="iroas",
                title="Channel iROAS Comparison",
                template="plotly_white",
                text_auto=".2f"
            )
            st.plotly_chart(roi_fig, use_container_width=True)

            st.dataframe(roi, use_container_width=True)
        else:
            st.info("Run and approve an MMM model to populate model_results.")
    except Exception as error:
        st.warning(f"Model results unavailable: {error}")

    if not filtered.empty:
        channel_columns = [
            column for column in ["TV", "Paid Social", "Paid Search", "Online Video", "Retail Media"]
            if column in filtered.columns
        ]
        if channel_columns:
            allocation = filtered[channel_columns].sum().reset_index()
            allocation.columns = ["Channel", "Spend"]
            budget_fig = px.pie(
                allocation,
                names="Channel",
                values="Spend",
                title="Current Media Budget Allocation",
                hole=0.45
            )
            st.plotly_chart(budget_fig, use_container_width=True)

st.sidebar.markdown("### Agent Execution Log")
for event in execution_log:
    st.sidebar.caption(event)