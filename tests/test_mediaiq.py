from pathlib import Path

import numpy as np
import pandas as pd

from agents.model_agent import ModelAgent
from core.data_quality import clean_media_data, inspect_file
from core.demo_mode import demo_answer, demo_prepare_data, ensure_demo_database
from core.mmm import MEDIA_CHANNELS, train_mmm
from core.optimizer import optimize_budget
from core.query_tools import get_brand_roi


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_required_synthetic_csv_files_exist():
    for name in ("sales.csv", "media.csv", "media_challenged.csv", "promotions.csv"):
        assert (PROJECT_ROOT / "data" / "raw" / name).is_file()


def test_csv_schemas_load():
    frames = {
        "sales": pd.read_csv(PROJECT_ROOT / "data" / "raw" / "sales.csv"),
        "media": pd.read_csv(PROJECT_ROOT / "data" / "raw" / "media_challenged.csv"),
        "promotions": pd.read_csv(PROJECT_ROOT / "data" / "raw" / "promotions.csv"),
    }
    assert {"Date", "Brand", "Revenue", "Units"} <= set(frames["sales"].columns)
    assert {"Date", "Brand", "Channel", "Spend", "Impressions"} <= set(frames["media"].columns)
    assert {"Date", "Brand", "Promotion", "Discount"} <= set(frames["promotions"].columns)


def test_data_cleaning_detects_demo_issues():
    media = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "media_challenged.csv")
    cleaned, issues, invalid = clean_media_data(media)
    assert "Negative media spend detected" in issues
    assert "Missing impressions detected" in issues
    assert "Duplicate media records detected" in issues
    assert len(cleaned) == 2338
    assert not invalid.empty


def test_demo_preparation_retains_channel_columns():
    result = demo_prepare_data()
    assert len(result) == 468
    assert set(MEDIA_CHANNELS) <= set(result.columns)
    assert "Spend" in result.columns
    assert "Impressions" in result.columns


def test_train_mmm_for_every_brand():
    data = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "analytical_dataset.csv")
    for brand in ("FreshGlow", "NutriBite", "PureWash"):
        result = train_mmm(data, brand)
        assert np.isfinite(result["wape"])
        assert set(MEDIA_CHANNELS) <= set(result["features"].columns)


def test_demo_database_and_insight_queries():
    ensure_demo_database()
    for brand in ("FreshGlow", "NutriBite", "PureWash"):
        roi = get_brand_roi(brand)
        assert not roi.empty

    roi_answer = demo_answer("Which channel has the highest ROI for FreshGlow?")
    assert "FreshGlow" in roi_answer["answer"]
    assert not roi_answer["data"].empty

    sales_answer = demo_answer("How has revenue changed for NutriBite?")
    assert "NutriBite" in sales_answer["answer"]
    assert not sales_answer["data"].empty

    unknown_answer = demo_answer("Tell me about quantum computing.")
    assert unknown_answer["intent"] == "UNKNOWN"


def test_optimizer_sums_budget_and_respects_bounds():
    channels = ["TV", "Paid Social", "Paid Search"]
    response_functions = {
        channel: (lambda budget, channel=channel: 1000 + 0.5 * budget - 0.0000001 * budget * budget)
        for channel in channels
    }
    minimums = {channel: 10000 for channel in channels}
    maximums = {channel: 700000 for channel in channels}
    allocation = optimize_budget(
        response_functions,
        total_budget=1000000,
        minimums=minimums,
        maximums=maximums,
    )
    assert abs(sum(allocation.values()) - 1000000) < 1e-6
    for channel, budget in allocation.items():
        assert minimums[channel] <= budget <= maximums[channel]
