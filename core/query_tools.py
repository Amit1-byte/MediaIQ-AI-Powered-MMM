import duckdb

def execute_query(query, params=None):

    con = duckdb.connect(
        "data/mediaiq.duckdb",
        read_only=True
    )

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
