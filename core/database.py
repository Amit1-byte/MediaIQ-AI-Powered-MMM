import duckdb

def create_database():

    con = duckdb.connect(
        "data/mediaiq.duckdb"
    )

    con.execute("""
        CREATE OR REPLACE TABLE media_data AS
        SELECT *
        FROM read_csv_auto(
            'data/processed/analytical_dataset.csv'
        )
    """)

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
