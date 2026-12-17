from pathlib import Path

import pandas as pd

from core.data_quality import clean_media_data, inspect_file
from core.llm import ask_llm, ask_llm_json


class DataAgent:
    media_schema = ["Brand", "Channel", "Spend", "Impressions", "Date"]

    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    DATA_DIR = PROJECT_ROOT / "data"
    RAW_DIR = DATA_DIR / "raw"
    PROCESSED_DIR = DATA_DIR / "processed"
    REPORT_DIR = DATA_DIR / "reports"

    def propose_media_mapping(self, columns):
        prompt = f"""
        The incoming media dataset contains these columns:
        {columns}

        The analytical schema requires:
        {self.media_schema}

        Return proposed mappings as a JSON object whose keys are required
        analytical column names and whose values are exact incoming column
        names. Map Campaign to Channel when that is the best available match.
        Prefer exact column-name matches.
        Do not invent columns. Return only the JSON object. Example shape:
        {{"Brand": "Brand_Name", "Channel": "Campaign",
          "Spend": "Spend_INR", "Impressions": "Impressions",
          "Date": "Week_Ending"}}
        """

        try:
            mapping = ask_llm_json(
                "You map data schemas. Return a valid JSON object only.",
                prompt,
            )
        except Exception:
            mapping = {}

        if not isinstance(mapping, dict):
            raise ValueError("The LLM column mapping must be a JSON object.")

        available_sources = set(columns)
        aliases = {"Channel": ("Channel", "Campaign")}
        resolved = {}

        for target in self.media_schema:
            if target in available_sources:
                resolved[target] = target
                continue

            proposed_source = mapping.get(target)
            if proposed_source in available_sources:
                resolved[target] = proposed_source
                continue

            for alias in aliases.get(target, ()):
                if alias in available_sources:
                    resolved[target] = alias
                    break

        missing_targets = set(self.media_schema) - set(resolved)
        if missing_targets:
            raise ValueError(
                f"No source column could be mapped for required columns: "
                f"{sorted(missing_targets)}"
            )

        selected_sources = [resolved[target] for target in self.media_schema]
        if len(set(selected_sources)) != len(selected_sources):
            raise ValueError("Multiple fields are mapped to the same source column.")

        return resolved

    def run(self):
        print("Data Agent started")

        sales_path = self.RAW_DIR / "sales.csv"
        media_path = self.RAW_DIR / "media_challenged.csv"
        promo_path = self.RAW_DIR / "promotions.csv"
        for path in (sales_path, media_path, promo_path):
            if not path.is_file():
                raise FileNotFoundError(
                    f"Required demo input dataset not found: {path}"
                )

        # Step 1: Inspect source files
        sales_report = inspect_file(sales_path)
        media_source = pd.read_csv(media_path)
        media_report = inspect_file(media_path)

        # Step 2: Ask the LLM to decide how source fields map to our schema.
        column_mapping = self.propose_media_mapping(list(media_source.columns))
        print("Proposed media column mapping:", column_mapping)
        media_source = media_source.rename(
            columns={source: target for target, source in column_mapping.items()}
        )

        missing_columns = set(self.media_schema) - set(media_source.columns)
        if missing_columns:
            raise ValueError(
                f"Mapped media data is missing required columns: {sorted(missing_columns)}"
            )

        # Step 3: Let AI interpret the source quality issues.
        prompt = f"""
        You are a senior FMCG data engineer.

        Analyze these source reports.

        SALES:
        {sales_report}

        MEDIA:
        {media_report}

        Explain the data quality risks
        and recommended actions.
        """

        try:
            explanation = ask_llm(
                "You are a data engineering specialist.",
                prompt,
            )
        except Exception:
            explanation = (
                "Deterministic quality summary: channel names were standardized, "
                "negative spend and invalid dates were quarantined, and duplicate "
                "Date/Brand/Channel records were handled without deleting legitimate "
                "Campaign records when a Campaign key is present."
            )

        print(explanation)

        # Step 4: Execute cleaning
        sales = pd.read_csv(sales_path)
        media, issues, invalid = clean_media_data(media_source)
        promotions = pd.read_csv(promo_path)

        # Step 5: Standardize dates
        for df in [sales, media, promotions]:
            df["Date"] = pd.to_datetime(df["Date"])

        # Step 6: Aggregate media by week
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
            {
                "Spend": "sum",
                "Impressions": lambda values: values.sum(min_count=1),
                "Impressions_Missing": "any",
            }
        )
        media_agg = media_agg.merge(
            media_wide,
            on=["Date", "Brand"],
            how="left",
            validate="one_to_one",
        )

        # Step 7: Join datasets
        final = sales.merge(
            media_agg,
            on=["Date", "Brand"],
            how="left",
            validate="one_to_one",
        )

        final = final.merge(
            promotions,
            on=["Date", "Brand"],
            how="left",
            validate="one_to_one",
        )

        # Step 8: Check missing records
        final["Spend"] = final["Spend"].fillna(0)

        # Preserve source missingness; do not treat it as zero exposure.
        final["Impressions_Missing"] = final["Impressions_Missing"].fillna(
            final["Impressions"].isna()
        )

        self.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        self.REPORT_DIR.mkdir(parents=True, exist_ok=True)
        analytical_path = self.PROCESSED_DIR / "analytical_dataset.csv"
        invalid_path = self.REPORT_DIR / "quarantined_records.csv"
        final.to_csv(analytical_path, index=False)
        invalid.to_csv(invalid_path, index=False)

        print("Dataset created!")
        print("Issues:", issues)

        return final


if __name__ == "__main__":
    DataAgent().run()

