import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime
from pathlib import Path

from agents.data_agent import DataAgent
from agents.model_agent import ModelAgent
from agents.insight_agent import InsightAgent
from core.query_tools import get_brand_sales, get_brand_roi
from core.demo_mode import (
    DEMO_MODE,
    demo_answer,
    demo_model_request,
    demo_prepare_data,
    ensure_demo_database,
)
from core.optimizer import optimize_budget
from core.mmm import BASELINE_DECAY, adstock, hill

PROJECT_ROOT = Path(__file__).resolve().parent
ANALYTICAL_PATH = PROJECT_ROOT / "data" / "processed" / "analytical_dataset.csv"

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

@st.cache_data(ttl=300)
def load_analytical_data():
    if not ANALYTICAL_PATH.is_file():
        return pd.DataFrame()
    data = pd.read_csv(ANALYTICAL_PATH)
    if "Date" in data:
        data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    return data


@st.cache_resource
def initialize_demo():
    if DEMO_MODE:
        return ensure_demo_database()
    return None


initialize_demo()
analytical = load_analytical_data()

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
            st.cache_data.clear()
            analytical = load_analytical_data()

            st.success("Dataset generated!")

            st.dataframe(result.head(20))

            st.metric(
                "Dataset rows",
                len(result)
            )
            if DEMO_MODE:
                preparation = getattr(result, "attrs", {}).get("preparation", {})
                if preparation:
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Rows processed", preparation.get("rows_processed", len(result)))
                    c2.metric("Invalid/quarantined", preparation.get("invalid_records", 0))
                    c3.metric("Missing media values", preparation.get("media", {}).get("missing_values", {}).get("Impressions", 0))
                    c4.metric("Final rows", preparation.get("final_rows", len(result)))

with tab2:

    st.header("MMM Model Development")

    brand = st.selectbox(
        "Select Brand",
        ["FreshGlow", "NutriBite", "PureWash"]
    )

    if st.button("Train MMM"):

        with st.spinner("Training model..."):
            model_version = "demo-v1" if DEMO_MODE else "prototype-v1"
            result = model_agent.run_approved_model(brand, model_version)
            log_event(f"MMM trained for {brand}")
            st.session_state["mmm_result"] = result
            st.session_state["mmm_brand"] = brand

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

    if "mmm_result" in st.session_state:
        st.subheader("Budget Optimization")
        st.caption("Expected outcomes are model estimates, not guaranteed returns.")
        total_budget = st.number_input(
            "Total budget",
            min_value=100000.0,
            value=1000000.0,
            step=100000.0,
        )
        channels = [
            channel for channel in ["TV", "Paid Social", "Paid Search", "Online Video", "Retail Media"]
            if channel in st.session_state["mmm_result"]["features"].columns
        ]
        minimums = {}
        maximums = {}
        cols = st.columns(len(channels))
        for index, channel in enumerate(channels):
            with cols[index]:
                minimums[channel] = st.number_input(
                    f"{channel} minimum",
                    min_value=0.0,
                    value=0.0,
                    step=10000.0,
                    key=f"minimum_{channel}",
                )
                maximums[channel] = st.number_input(
                    f"{channel} maximum",
                    min_value=0.0,
                    value=max(float(total_budget), 100000.0),
                    step=10000.0,
                    key=f"maximum_{channel}",
                )

        if st.button("Optimize Budget"):
            try:
                fitted = st.session_state["mmm_result"]
                model = fitted["model"]
                feature_template = fitted["features"].iloc[-1:].copy()

                def make_response(channel):
                    def response(budget):
                        scenario = feature_template.copy()
                        transformed = adstock(
                            np.array([float(budget)]),
                            BASELINE_DECAY[channel],
                        )
                        scenario[channel] = hill(
                            transformed,
                            half_sat=feature_template[channel].median(),
                        )[0]
                        return float(model.predict(scenario)[0])
                    return response

                response_functions = {
                    channel: make_response(channel)
                    for channel in channels
                }
                allocation = optimize_budget(
                    response_functions,
                    float(total_budget),
                    minimums,
                    maximums,
                )
                allocation_df = pd.DataFrame({
                    "Channel": list(allocation),
                    "Allocated Budget": list(allocation.values()),
                })
                st.dataframe(allocation_df)
                st.caption(
                    f"Allocated total: {sum(allocation.values())/1:,.2f}"
                )
                st.plotly_chart(
                    px.pie(
                        allocation_df,
                        names="Channel",
                        values="Allocated Budget",
                        title="Optimized Channel Allocation",
                        hole=0.45,
                    ),
                    use_container_width=True,
                )
            except Exception as error:
                st.error(f"Optimization could not run: {error}")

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