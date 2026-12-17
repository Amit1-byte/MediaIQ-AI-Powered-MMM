from pathlib import Path

import pandas as pd


def inspect_file(file_path):
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Required input dataset not found: {path}")

    df = pd.read_csv(path)
    return {
        "rows": len(df),
        "columns": list(df.columns),
        "missing_values": df.isnull().sum().to_dict(),
        "duplicate_rows": int(df.duplicated().sum()),
        "data_types": df.dtypes.astype(str).to_dict(),
    }


def standardize_channel(df):
    channel_mapping = {
        "FB": "Paid Social",
        "Facebook Ads": "Paid Social",
        "Meta Ads": "Paid Social",
        "Google Search": "Paid Search",
        "YT": "Online Video",
    }
    df = df.copy()
    df["Channel"] = df["Channel"].replace(channel_mapping)
    return df


def validate_media(df):
    issues = []
    if "Spend" in df and (df["Spend"] < 0).any():
        issues.append("Negative media spend detected")
    if "Impressions" in df and df["Impressions"].isnull().any():
        issues.append("Missing impressions detected")

    key_columns = ["Date", "Brand", "Channel"]
    if "Campaign" in df.columns:
        key_columns.append("Campaign")
    if df.duplicated(subset=key_columns).any():
        issues.append("Duplicate media records detected")
    return issues


def clean_media(file_path):
    df = pd.read_csv(file_path)
    return clean_media_data(df)


def clean_media_data(df):
    df = df.copy()
    required = {"Date", "Brand", "Channel", "Spend"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Media dataset is missing required columns: {sorted(missing)}"
        )

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = standardize_channel(df)
    issues = validate_media(df)
    invalid_parts = []

    negative = df[df["Spend"] < 0].copy()
    if not negative.empty:
        negative["Quarantine_Reason"] = "Negative spend"
        invalid_parts.append(negative)

    invalid_dates = df[df["Date"].isna()].copy()
    if not invalid_dates.empty:
        invalid_dates["Quarantine_Reason"] = "Invalid date"
        invalid_parts.append(invalid_dates)

    df = df[df["Spend"].notna() & (df["Spend"] >= 0)]
    df = df[df["Date"].notna() & df["Brand"].notna() & df["Channel"].notna()]

    key_columns = ["Date", "Brand", "Channel"]
    if "Campaign" in df.columns:
        key_columns.append("Campaign")

    duplicate_mask = df.duplicated(subset=key_columns, keep="first")
    duplicates = df.loc[duplicate_mask].copy()
    if not duplicates.empty:
        duplicates["Quarantine_Reason"] = "Duplicate Date/Brand/Channel record"
        invalid_parts.append(duplicates)
    df = df.loc[~duplicate_mask].copy()

    if invalid_parts:
        invalid = pd.concat(invalid_parts, ignore_index=True)
        invalid = invalid.loc[:, ~invalid.columns.duplicated()]
    else:
        invalid = df.iloc[0:0].copy()
    return df, issues, invalid
