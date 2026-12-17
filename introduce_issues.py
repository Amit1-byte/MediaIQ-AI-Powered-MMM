from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
MEDIA_PATH = PROJECT_ROOT / "data" / "raw" / "media.csv"
CHALLENGED_PATH = PROJECT_ROOT / "data" / "raw" / "media_challenged.csv"

media = pd.read_csv(MEDIA_PATH)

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

media.to_csv(CHALLENGED_PATH, index=False)

print("Data challenges introduced.")
