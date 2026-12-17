import pandas as pd
import numpy as np
import os
from pathlib import Path

np.random.seed(42)

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REPORT_DIR = DATA_DIR / "reports"
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

dates = pd.date_range(
    start="2024-01-01",
    periods=156,
    freq="W-MON"
)

brands = ["FreshGlow", "NutriBite", "PureWash"]

channels = [
    "TV",
    "Paid Social",
    "Paid Search",
    "Online Video",
    "Retail Media"
]

base_sales = {
    "FreshGlow": 5000000,
    "NutriBite": 3500000,
    "PureWash": 4200000
}

media_records = []
sales_records = []
promo_records = []
ground_truth = []

channel_decay = {
    "TV": 0.65,
    "Paid Social": 0.45,
    "Paid Search": 0.25,
    "Online Video": 0.55,
    "Retail Media": 0.35
}

channel_alpha = {
    "TV": 1.4,
    "Paid Social": 1.6,
    "Paid Search": 1.8,
    "Online Video": 1.5,
    "Retail Media": 1.7
}

channel_coefficient = {
    "FreshGlow": {"TV": 900000, "Paid Social": 700000, "Paid Search": 650000, "Online Video": 580000, "Retail Media": 520000},
    "NutriBite": {"TV": 650000, "Paid Social": 620000, "Paid Search": 560000, "Online Video": 500000, "Retail Media": 470000},
    "PureWash": {"TV": 720000, "Paid Social": 680000, "Paid Search": 600000, "Online Video": 540000, "Retail Media": 490000}
}

def adstock(values, decay):
    result = np.zeros(len(values))
    for i, value in enumerate(values):
        result[i] = value + (decay * result[i - 1] if i > 0 else 0)
    return result

def hill(values, alpha, half_sat):
    values = np.maximum(values, 0)
    return values ** alpha / (values ** alpha + half_sat ** alpha)

for brand in brands:
    brand_spend = {
        channel: np.array([
            np.random.uniform(100000, 800000)
            for _ in dates
        ])
        for channel in channels
    }

    adstocked = {
        channel: adstock(brand_spend[channel], channel_decay[channel])
        for channel in channels
    }

    half_sat = {
        channel: max(np.median(adstocked[channel]), 1)
        for channel in channels
    }

    for i, date in enumerate(dates):

        seasonality = (
            1 + 0.12 * np.sin(2 * np.pi * i / 52)
        )

        festive = 1.25 if date.month in [10, 11] else 1

        promotion = np.random.choice(
            [0, 1],
            p=[0.8, 0.2]
        )

        media_effect = 0

        for channel in channels:

            spend = brand_spend[channel][i]
            impressions = spend * np.random.uniform(50, 100)

            media_records.append({
                "Date": date,
                "Brand": brand,
                "Channel": channel,
                "Spend": spend,
                "Impressions": impressions
            })

            saturation = hill(
                np.array([adstocked[channel][i]]),
                channel_alpha[channel],
                half_sat[channel]
            )[0]
            media_effect += channel_coefficient[brand][channel] * saturation

        revenue = (
            base_sales[brand] * seasonality * festive
            + media_effect
            + promotion * 300000
            + np.random.normal(0, 200000)
        )

        sales_records.append({
            "Date": date,
            "Brand": brand,
            "Revenue": max(revenue, 0),
            "Units": max(int(revenue / 50), 0)
        })

        promo_records.append({
            "Date": date,
            "Brand": brand,
            "Promotion": promotion,
            "Discount": np.random.uniform(0, 0.2)
        })

    for channel in channels:
        ground_truth.append({
            "Brand": brand,
            "Channel": channel,
            "Adstock_Decay": channel_decay[channel],
            "Hill_Alpha": channel_alpha[channel],
            "Half_Saturation": float(half_sat[channel]),
            "Media_Response_Coefficient": channel_coefficient[brand][channel],
            "Baseline_Sales": base_sales[brand],
            "Promotion_Effect": 300000,
            "Seasonality_Amplitude": 0.12
        })

pd.DataFrame(sales_records).to_csv(RAW_DIR / "sales.csv", index=False)

pd.DataFrame(media_records).to_csv(RAW_DIR / "media.csv", index=False)

pd.DataFrame(promo_records).to_csv(RAW_DIR / "promotions.csv", index=False)

pd.DataFrame(ground_truth).to_csv(
    DATA_DIR / "synthetic_ground_truth.csv",
    index=False
)

print("Synthetic datasets created!")