import numpy as np
import pandas as pd

from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error, r2_score

MEDIA_CHANNELS = [
    "TV",
    "Paid Social",
    "Paid Search",
    "Online Video",
    "Retail Media"
]

BASELINE_DECAY = {
    "TV": 0.4,
    "Paid Social": 0.3,
    "Paid Search": 0.2,
    "Online Video": 0.4,
    "Retail Media": 0.2
}

def adstock(x, decay):

    result = np.zeros(len(x))

    for i in range(len(x)):

        previous = result[i-1] if i > 0 else 0

        result[i] = x[i] + decay * previous

    return result

def hill(x, alpha=1.5, half_sat=None):

    x = np.maximum(x, 0)

    if half_sat is None:
        half_sat = max(np.median(x), 1)

    return (
        x ** alpha
        / (x ** alpha + half_sat ** alpha)
    )

def train_mmm(df, brand, decay_values=None):
    required = {"Brand", "Date", "Revenue"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Analytical dataset is missing required columns: {sorted(missing)}"
        )

    missing_channels = [channel for channel in MEDIA_CHANNELS if channel not in df.columns]
    if missing_channels:
        raise ValueError(
            f"Analytical dataset is missing model channels: {missing_channels}"
        )

    decay_values = decay_values or BASELINE_DECAY

    data = df[df["Brand"] == brand].copy()

    data = data.sort_values("Date")

    data = data.drop_duplicates("Date").set_index("Date")

    X = pd.DataFrame(index=data.index)

    for channel in MEDIA_CHANNELS:
        if channel not in data.columns:
            X[channel] = 0
            continue

        transformed = adstock(
            data[channel].fillna(0).values,
            decay_values[channel]
        )

        X[channel] = hill(transformed)

    X["Promotion"] = data["Promotion"].fillna(0)

    X["Trend"] = np.arange(len(X))

    X["Annual_Seasonality"] = np.sin(
        2 * np.pi * np.arange(len(X)) / 52
    )

    X["Annual_Seasonality_2"] = np.cos(
        2 * np.pi * np.arange(len(X)) / 52
    )

    y = data["Revenue"]

    # Time-based holdout
    split = int(len(X) * 0.8)

    X_train = X.iloc[:split]
    X_test = X.iloc[split:]

    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

    model = Ridge(alpha=1.0)

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    wape = (
        np.abs(y_test - predictions).sum()
        / max(np.abs(y_test).sum(), 1)
    )

    return {
        "model": model,
        "features": X,
        "coefficients": dict(
            zip(X.columns, model.coef_)
        ),
        "wape": float(wape),
        "r2": float(r2_score(y_test, predictions)),
        "rmse": float(
            np.sqrt(mean_squared_error(y_test, predictions))
        ),
        "actual": y_test,
        "predicted": predictions
    }