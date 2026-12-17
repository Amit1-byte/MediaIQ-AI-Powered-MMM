from pathlib import Path

from core.mmm import train_mmm
from core.mmm import MEDIA_CHANNELS
from core.llm import ask_llm
from core.database import create_database
from core.roi import calculate_channel_contribution, calculate_iroas
import pandas as pd

class ModelAgent:

    def __init__(self):
        self.results = {}
        self.PROJECT_ROOT = Path(__file__).resolve().parent.parent
        self.ANALYTICAL_PATH = (
            self.PROJECT_ROOT / "data" / "processed" / "analytical_dataset.csv"
        )

    def run_model(self, brand):
        if not self.ANALYTICAL_PATH.is_file():
            raise FileNotFoundError(
                f"Required analytical dataset not found: {self.ANALYTICAL_PATH}"
            )
        df = pd.read_csv(self.ANALYTICAL_PATH)

        result = train_mmm(df, brand)

        self.results[brand] = result

        return result

    def run_approved_model(
        self,
        brand,
        model_version,
        decay_values=None
    ):

        df = pd.read_csv(self.ANALYTICAL_PATH)

        result = train_mmm(df, brand, decay_values)
        self.results[brand] = result

        brand_data = df[df["Brand"] == brand]
        rows = []

        for channel in MEDIA_CHANNELS:
            contribution = calculate_channel_contribution(
                result["model"],
                result["features"],
                channel
            )

            incremental_revenue = float(
                max(contribution.sum(), 0)
            )
            media_spend = (
                float(brand_data[channel].sum())
                if channel in brand_data.columns
                else 0.0
            )
            iroas = calculate_iroas(
                incremental_revenue,
                media_spend
            )

            rows.append((
                brand,
                channel,
                incremental_revenue,
                media_spend,
                iroas,
                model_version
            ))

        con = create_database()
        con.execute(
            "DELETE FROM model_results "
            "WHERE brand = ? AND model_version = ?",
            [brand, model_version]
        )
        con.executemany(
            """
            INSERT INTO model_results
                (brand, channel, contribution, media_spend, iroas, model_version)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows
        )
        con.close()

        return result

    def compare_tv_adstock(self, brand):

        df = pd.read_csv(self.ANALYTICAL_PATH)

        baseline = {
            "TV": 0.4,
            "Paid Social": 0.3,
            "Paid Search": 0.2,
            "Online Video": 0.4,
            "Retail Media": 0.2
        }

        alternative = {
            **baseline,
            "TV": 0.7
        }

        result_1 = train_mmm(
            df, brand, baseline
        )

        result_2 = train_mmm(
            df, brand, alternative
        )

        comparison = pd.DataFrame({
            "Metric": ["WAPE", "R2", "RMSE"],
            "Baseline": [
                result_1["wape"],
                result_1["r2"],
                result_1["rmse"]
            ],
            "Alternative": [
                result_2["wape"],
                result_2["r2"],
                result_2["rmse"]
            ]
        })

        return comparison

    def business_iteration(
        self,
        brand,
        business_request
    ):

        current = self.results.get(brand)

        if current is None:
            current = self.run_model(brand)

        prompt = f"""
        You are a senior Marketing Mix Modeling expert.

        Brand: {brand}

        Current model:
        WAPE = {current['wape']}
        R2 = {current['r2']}

        Business stakeholder request:
        {business_request}

        Propose a technically valid model experiment.

        Do not manually force any channel contribution.
        Explain what should be tested and why.
        """

        recommendation = ask_llm(
            "You are an expert MMM model scientist.",
            prompt
        )

        return recommendation