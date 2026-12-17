from pathlib import Path

import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "mediaiq.duckdb"
ANALYTICAL_DATA_PATH = DATA_DIR / "processed" / "analytical_dataset.csv"

def execute_query(query, params=None):
    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"MediaIQ database not found: {DATABASE_PATH}"
        )
    con = duckdb.connect(str(DATABASE_PATH), read_only=True)

    result = con.execute(
        query,
        params or []
    ).df()

    con.close()

    return result

def get_brand_sales(brand):

    query = """
        SELECT
            Brand,
            SUM(Revenue) AS Total_Revenue,
            SUM(Units) AS Total_Units

        FROM media_data

        WHERE Brand = ?

        GROUP BY Brand
    """

    return execute_query(query, [brand])

def get_brand_roi(brand):

    query = """
        SELECT
            Brand,
            Channel,
            contribution,
            media_spend,
            iroas

        FROM model_results

        WHERE Brand = ?
    """

    return execute_query(query, [brand])

def get_all_brand_roi():

    query = """
        SELECT
            Brand,
            SUM(contribution) AS Total_Contribution,
            SUM(media_spend) AS Total_Spend,
            SUM(contribution) /
            NULLIF(SUM(media_spend), 0) AS Blended_iROAS

        FROM model_results

        GROUP BY Brand
    """

    return execute_query(query)


def get_brand_media_spend(brand):
    if not ANALYTICAL_DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Required analytical dataset not found: {ANALYTICAL_DATA_PATH}"
        )
    data = pd.read_csv(ANALYTICAL_DATA_PATH)
    selected = data[data["Brand"] == brand]
    if selected.empty:
        return pd.DataFrame(columns=["Brand", "Total_Media_Spend"])
    return pd.DataFrame({
        "Brand": [brand],
        "Total_Media_Spend": [float(selected["Spend"].sum())],
    })


def get_brand_revenue_history(brand):
    if not ANALYTICAL_DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Required analytical dataset not found: {ANALYTICAL_DATA_PATH}"
        )
    data = pd.read_csv(ANALYTICAL_DATA_PATH)
    selected = data[data["Brand"] == brand]
    if selected.empty:
        return pd.DataFrame(columns=["Date", "Brand", "Revenue", "Units"])
    return selected[["Date", "Brand", "Revenue", "Units"]].sort_values("Date")


def get_highest_revenue_brand():
    if not ANALYTICAL_DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Required analytical dataset not found: {ANALYTICAL_DATA_PATH}"
        )
    data = pd.read_csv(ANALYTICAL_DATA_PATH)
    totals = (
        data.groupby("Brand", as_index=False)["Revenue"]
        .sum()
        .rename(columns={"Revenue": "Total_Revenue"})
    )
    if totals.empty:
        return totals
    return totals.sort_values("Total_Revenue", ascending=False).head(1)


def get_channel_contribution(brand):
    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"MediaIQ database not found: {DATABASE_PATH}"
        )
    query = """
        SELECT Brand, Channel, contribution, media_spend, iroas
        FROM model_results
        WHERE Brand = ?
        ORDER BY contribution DESC
    """
    return execute_query(query, [brand])
