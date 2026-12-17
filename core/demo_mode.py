import os

import pandas as pd
from dotenv import load_dotenv

from core.query_tools import get_all_brand_roi, get_brand_roi, get_brand_sales

load_dotenv()

DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"


def demo_prepare_data():
    sales = pd.read_csv("data/raw/sales.csv")
    media = pd.read_csv("data/raw/media_challenged.csv")
    promotions = pd.read_csv("data/raw/promotions.csv")

    media = media.copy()
    media["Date"] = pd.to_datetime(media["Date"])
    channel_mapping = {
        "FB": "Paid Social",
        "Facebook Ads": "Paid Social",
        "Meta Ads": "Paid Social",
        "Google Search": "Paid Search",
        "YT": "Online Video",
    }
    media["Channel"] = media["Channel"].replace(channel_mapping)
    media = media.drop_duplicates(
        subset=["Date", "Brand", "Channel"],
        keep="first",
    )
    media = media[media["Spend"] >= 0].copy()

    wide = media.pivot_table(
        index=["Date", "Brand"],
        columns="Channel",
        values="Spend",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()
    wide.columns.name = None

    media = media.assign(
        Impressions_Missing=media["Impressions"].isna()
    ).groupby(
        ["Date", "Brand"],
        as_index=False,
    ).agg(
        Spend=("Spend", "sum"),
        Impressions=("Impressions", lambda values: values.sum(min_count=1)),
        Impressions_Missing=("Impressions_Missing", "any"),
    )
    media = media.merge(wide, on=["Date", "Brand"], how="left")

    for frame in (sales, promotions):
        frame["Date"] = pd.to_datetime(frame["Date"])

    result = sales.merge(media, on=["Date", "Brand"], how="left")
    result = result.merge(promotions, on=["Date", "Brand"], how="left")
    result["Spend"] = result["Spend"].fillna(0)
    result["Impressions_Missing"] = result["Impressions_Missing"].fillna(
        result["Impressions"].isna()
    )

    result.to_csv("data/processed/analytical_dataset.csv", index=False)
    return result


def demo_model_request(brand, business_request):
    request = (business_request or "").lower()
    if "tv" in request or "television" in request:
        experiment = "Test a higher TV adstock decay value (for example, 0.70) "
        experiment += "against the current baseline of 0.40."
    elif "social" in request:
        experiment = "Test the Paid Social decay and saturation settings "
        experiment += "against the current model baseline."
    else:
        experiment = "Run a holdout-stable sensitivity test for the selected "
        experiment += "channel and compare WAPE, R-squared, and RMSE."

    return (
        f"Demonstration experiment for {brand}: {experiment} "
        "Keep all other channels and preprocessing fixed so the comparison "
        "isolates the requested model change."
    )


def demo_answer(question):
    question_lower = (question or "").lower()
    brand = next(
        (
            candidate
            for candidate in ("freshglow", "nutribite", "purewash")
            if candidate in question_lower
        ),
        "freshglow",
    )
    brand_name = {
        "freshglow": "FreshGlow",
        "nutribite": "NutriBite",
        "purewash": "PureWash",
    }[brand]

    if "compare" in question_lower or "which brand" in question_lower:
        data = get_all_brand_roi()
        intent = "BRAND_COMPARISON"
        if not data.empty:
            highest = data.loc[data["Blended_iROAS"].idxmax()]
            brand_column = highest.get("brand", highest.get("Brand", "Unknown brand"))
            answer = (
                f"{brand_column} has the highest blended iROAS "
                f"in the demonstration dataset "
                f"({float(highest['Blended_iROAS']):.2f})."
            )
        else:
            answer = "No brand comparison results are available."

    elif "highest roi" in question_lower or "highest iroas" in question_lower:
        roi = get_brand_roi(brand_name)
        if not roi.empty:
            highest = roi.loc[roi["iroas"].idxmax()]
            data = roi
            channel_name = highest.get("channel", highest.get("Channel", "Unknown channel"))
            answer = (
                f"{channel_name} has the highest estimated iROAS "
                f"for {brand_name} in the demonstration dataset "
                f"({float(highest['iroas']):.2f})."
            )
        else:
            data = pd.DataFrame()
            answer = f"No model ROI results are available for {brand_name}."
        intent = "CHANNEL_ROI"

    elif "sales" in question_lower or "revenue" in question_lower:
        data = get_brand_sales(brand_name)
        intent = "SALES"
        if not data.empty:
            row = data.iloc[0]
            answer = (
                f"{brand_name} has total revenue "
                f"{float(row['Total_Revenue']):,.0f} and "
                f"{int(row['Total_Units']):,.0f} units "
                "in the demonstration dataset."
            )
        else:
            answer = f"No sales data is available for {brand_name}."

    else:
        data = pd.DataFrame()
        intent = "UNKNOWN"
        answer = "This question is not covered by the current demonstration scenarios."

    return {
        "intent": intent,
        "answer": answer,
        "data": data,
        "agent": "Business Insight Agent",
        "mode": "Demonstration output",
    }
