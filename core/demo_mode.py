import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from core.data_quality import clean_media_data, inspect_file
from core.query_tools import (
    get_all_brand_roi,
    get_brand_media_spend,
    get_brand_revenue_history,
    get_brand_roi,
    get_brand_sales,
    get_channel_contribution,
    get_highest_revenue_brand,
)

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_PATH = DATA_DIR / "processed" / "analytical_dataset.csv"
REPORT_PATH = DATA_DIR / "reports" / "quarantined_records.csv"

DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"


def demo_prepare_data():
    sales_path = RAW_DIR / "sales.csv"
    media_path = RAW_DIR / "media_challenged.csv"
    promo_path = RAW_DIR / "promotions.csv"
    for path in (sales_path, media_path, promo_path):
        if not path.is_file():
            raise FileNotFoundError(
                f"Required hosted demo dataset not found: {path}"
            )

    sales_report = inspect_file(sales_path)
    media_report = inspect_file(media_path)
    promo_report = inspect_file(promo_path)

    sales = pd.read_csv(sales_path)
    media = pd.read_csv(media_path)
    promotions = pd.read_csv(promo_path)

    media, issues, invalid = clean_media_data(media)

    media["Impressions_Missing"] = media["Impressions"].isna()
    media_wide = media.pivot_table(
        index=["Date", "Brand"],
        columns="Channel",
        values="Spend",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()
    media_wide.columns.name = None

    media_agg = media.groupby(
        ["Date", "Brand"],
        as_index=False,
    ).agg(
        Spend=("Spend", "sum"),
        Impressions=("Impressions", lambda values: values.sum(min_count=1)),
        Impressions_Missing=("Impressions_Missing", "any"),
    )
    media_agg = media_agg.merge(
        media_wide,
        on=["Date", "Brand"],
        how="left",
        validate="one_to_one",
    )

    for frame in (sales, media_agg, promotions):
        if "Date" in frame:
            frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")

    result = sales.merge(
        media_agg,
        on=["Date", "Brand"],
        how="left",
        validate="one_to_one",
    ).merge(
        promotions,
        on=["Date", "Brand"],
        how="left",
        validate="one_to_one",
    )

    result["Spend"] = result["Spend"].fillna(0)
    result["Impressions_Missing"] = result["Impressions_Missing"].fillna(
        result["Impressions"].isna()
    )
    for channel in ["TV", "Paid Social", "Paid Search", "Online Video", "Retail Media"]:
        if channel not in result:
            result[channel] = 0.0
        result[channel] = result[channel].fillna(0.0)

    PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(PROCESSED_PATH, index=False)
    invalid.to_csv(REPORT_PATH, index=False)

    result.attrs["preparation"] = {
        "sales": sales_report,
        "media": media_report,
        "promotions": promo_report,
        "issues": issues,
        "invalid_records": len(invalid),
        "rows_processed": len(sales),
        "records_cleaned": len(result),
        "final_rows": len(result),
    }
    return result


def ensure_demo_database():
    from agents.model_agent import ModelAgent

    data = demo_prepare_data()
    model_agent = ModelAgent()
    for brand in ["FreshGlow", "NutriBite", "PureWash"]:
        model_agent.run_approved_model(brand, "demo-v1")
    return data


def demo_model_request(brand, business_request):
    request = (business_request or "").lower()
    if "tv" in request or "television" in request:
        experiment = "Test a higher TV adstock decay value (0.70) against the baseline (0.40)."
    elif "social" in request:
        experiment = "Test Paid Social decay and saturation settings against the baseline."
    elif "search" in request:
        experiment = "Test Paid Search saturation and spend-threshold sensitivity."
    else:
        experiment = "Run a holdout-stable sensitivity test for the selected channel."
    return (
        f"Demonstration experiment for {brand}: {experiment} "
        "Other channels and preprocessing remain fixed. "
        "This is a proposed model experiment, not a fitted result."
    )


def demo_answer(question):
    question_lower = (question or "").lower()
    valid_brands = {
        "freshglow": "FreshGlow",
        "nutribite": "NutriBite",
        "purewash": "PureWash",
    }
    brand = next(
        (name for key, name in valid_brands.items() if key in question_lower),
        None,
    )
    unknown_brand = brand is None

    if "which brand" in question_lower or "compare brand" in question_lower:
        intent = "BRAND_COMPARISON"
        data = get_all_brand_roi()
        if data.empty:
            answer = "No brand model results are available."
        else:
            column = "blended_iroas" if "blended_iroas" in data.columns else "Blended_iROAS"
            highest = data.loc[data[column].idxmax()]
            brand_name = highest.get("Brand", highest.get("brand", "Unknown brand"))
            answer = (
                f"{brand_name} has the highest blended iROAS in the available "
                f"demonstration model results ({float(highest[column]):.2f}). "
                "This is an estimated model result, not causal proof."
            )

    elif "compare" in question_lower and brand:
        intent = "BRAND_COMPARISON"
        second_brand = next(
            (name for key, name in valid_brands.items()
             if key in question_lower and name != brand),
            None,
        )
        if second_brand:
            data = pd.concat([
                get_brand_roi(brand),
                get_brand_roi(second_brand),
            ], ignore_index=True)
            answer = (
                f"{brand} and {second_brand} are compared using their fitted "
                "demonstration model estimates. Channel iROAS values are shown "
                "as model estimates, not guaranteed returns."
            )
        else:
            data = pd.DataFrame()
            answer = "Please specify two valid brands to compare."

    elif "highest revenue" in question_lower:
        intent = "HIGHEST_REVENUE"
        data = get_highest_revenue_brand()
        if data.empty:
            answer = "No revenue data is available."
        else:
            row = data.iloc[0]
            answer = (
                f"{row['Brand']} has the highest total revenue in the "
                f"demonstration dataset ({float(row['Total_Revenue']):,.0f})."
            )

    elif "highest" in question_lower and (
        "contribution" in question_lower or "roi" in question_lower or "iroas" in question_lower
    ):
        if unknown_brand:
            intent = "CHANNEL_ROI"
            data = pd.DataFrame()
            answer = "Please specify FreshGlow, NutriBite, or PureWash."
        else:
            intent = "CHANNEL_CONTRIBUTION"
            data = get_channel_contribution(brand)
            if data.empty:
                data = get_brand_roi(brand)
            if data.empty:
                answer = f"No model results are available for {brand}."
            else:
                value_column = "contribution" if "contribution" in data else "iroas"
                highest = data.loc[data[value_column].idxmax()]
                channel = highest.get("channel", highest.get("Channel", "Unknown channel"))
                answer = (
                    f"{channel} has the highest estimated "
                    f"{'contribution' if value_column == 'contribution' else 'iROAS'} "
                    f"for {brand} ({float(highest[value_column]):,.2f}). "
                    "This is a model estimate, not causal proof."
                )

    elif "media spend" in question_lower or "total spend" in question_lower:
        intent = "MEDIA_SPEND"
        if unknown_brand:
            data = pd.DataFrame()
            answer = "Please specify FreshGlow, NutriBite, or PureWash."
        else:
            data = get_brand_media_spend(brand)
            if data.empty:
                answer = f"No media spend data is available for {brand}."
            else:
                answer = (
                    f"{brand} has total media spend "
                    f"{float(data.iloc[0]['Total_Media_Spend']):,.0f} "
                    "in the demonstration dataset."
                )

    elif "revenue" in question_lower or "sales" in question_lower:
        intent = "SALES"
        if unknown_brand:
            data = pd.DataFrame()
            answer = "Please specify FreshGlow, NutriBite, or PureWash."
        else:
            data = get_brand_revenue_history(brand)
            if data.empty:
                answer = f"No sales data is available for {brand}."
            else:
                total = float(data["Revenue"].sum())
                answer = (
                    f"{brand} has total revenue {total:,.0f} across "
                    f"{len(data)} weekly records in the demonstration dataset."
                )

    elif "roi" in question_lower or "declined" in question_lower or "why" in question_lower:
        intent = "ROI_DIAGNOSTIC"
        if unknown_brand:
            data = pd.DataFrame()
            answer = "Please specify a valid brand for a diagnostic comparison."
        else:
            data = get_brand_roi(brand)
            answer = (
                f"The ROI for {brand} may vary with spend mix, adstock decay, "
                "saturation, promotions, seasonality, and model holdout fit. "
                "Inspect the channel estimates below; the available MMM output "
                "does not establish causal attribution."
            )

    else:
        intent = "UNKNOWN"
        data = pd.DataFrame()
        answer = "This question is not covered by the supported demonstration scenarios."

    return {
        "intent": intent,
        "answer": answer,
        "data": data,
        "agent": "Business Insight Agent",
        "mode": "Deterministic demonstration output",
    }
