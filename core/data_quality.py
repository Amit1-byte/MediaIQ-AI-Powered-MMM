import pandas as pd


def inspect_file(file_path):
	df = pd.read_csv(file_path)

	report = {
		"rows": len(df),
		"columns": list(df.columns),
		"missing_values": df.isnull().sum().to_dict(),
		"duplicate_rows": int(df.duplicated().sum()),
		"data_types": df.dtypes.astype(str).to_dict(),
	}

	return report


def standardize_channel(df):
	channel_mapping = {
		"FB": "Paid Social",
		"Facebook Ads": "Paid Social",
		"Meta Ads": "Paid Social",
		"Google Search": "Paid Search",
		"YT": "Online Video",
	}

	df["Channel"] = df["Channel"].replace(channel_mapping)
	return df


def validate_media(df):
	issues = []

	if (df["Spend"] < 0).any():
		issues.append("Negative media spend detected")

	if df["Impressions"].isnull().any():
		issues.append("Missing impressions detected")

	if df.duplicated(subset=["Date", "Brand", "Channel"]).any():
		issues.append("Duplicate media records detected")

	return issues


def clean_media(file_path):
	df = pd.read_csv(file_path)
	return clean_media_data(df)


def clean_media_data(df):
	df = df.copy()
	df["Date"] = pd.to_datetime(df["Date"])
	df = standardize_channel(df)

	issues = validate_media(df)

	# Quarantine duplicate records rather than silently deleting
	# potentially valid spend.
	df = df.drop_duplicates(
		subset=["Date", "Brand", "Channel"],
		keep="first",
	)

	# Exclude negative spend from analysis while retaining it for review.
	invalid = df[df["Spend"] < 0].copy()
	df = df[df["Spend"] >= 0].copy()

	return df, issues, invalid
