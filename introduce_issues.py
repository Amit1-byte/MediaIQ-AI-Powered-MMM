import pandas as pd

media = pd.read_csv("data/raw/media.csv")

# Introduce inconsistent channel names
media.loc[0, "Channel"] = "FB"
media.loc[1, "Channel"] = "Facebook Ads"

# Introduce duplicate record
media = pd.concat(
    [media, media.iloc[[5]]],
    ignore_index=True,
)

# Introduce negative spend
media.loc[10, "Spend"] = -50000

# Introduce missing impressions
media.loc[15, "Impressions"] = None

media.to_csv(
    "data/raw/media_challenged.csv",
    index=False,
)

print("Data challenges introduced.")
