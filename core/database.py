from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "mediaiq.duckdb"
ANALYTICAL_DATA_PATH = DATA_DIR / "processed" / "analytical_dataset.csv"

def create_database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ANALYTICAL_DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Required analytical dataset not found: {ANALYTICAL_DATA_PATH}"
        )

    con = duckdb.connect(str(DATABASE_PATH))

    con.execute("""
        CREATE OR REPLACE TABLE media_data AS
        SELECT * FROM read_csv_auto(?)
    """, [str(ANALYTICAL_DATA_PATH)])

    con.execute("""
        CREATE TABLE IF NOT EXISTS model_results (
            brand VARCHAR,
            channel VARCHAR,
            contribution DOUBLE,
            media_spend DOUBLE,
            iroas DOUBLE,
            model_version VARCHAR
        )
    """)

    return con
