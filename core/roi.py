def calculate_channel_contribution(
    model,
    features,
    channel
):

    full_prediction = model.predict(features)

    no_channel = features.copy()

    no_channel[channel] = 0

    baseline_prediction = model.predict(no_channel)

    contribution = (
        full_prediction - baseline_prediction
    )

    return contribution


def calculate_iroas(incremental_revenue, media_spend):

    if media_spend <= 0:
        return None

    return incremental_revenue / media_spend


def calculate_profit_roi(incremental_revenue, gross_margin, media_spend):
    if media_spend <= 0:
        return None

    incremental_gross_profit = incremental_revenue * gross_margin
    return (incremental_gross_profit - media_spend) / media_spend