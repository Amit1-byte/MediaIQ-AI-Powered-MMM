import numpy as np
from scipy.optimize import minimize

def optimize_budget(
    response_functions,
    total_budget,
    minimums,
    maximums
):

    channels = list(response_functions.keys())

    n = len(channels)

    def objective(budgets):

        total_revenue = sum(
            response_functions[channel](budgets[i])
            for i, channel in enumerate(channels)
        )

        return -total_revenue

    bounds = [
        (minimums[c], maximums[c])
        for c in channels
    ]

    constraint = {
        "type": "eq",
        "fun": lambda x: np.sum(x) - total_budget
    }

    initial = np.array([
        total_budget / n
        for _ in channels
    ])

    result = minimize(
        objective,
        initial,
        method="SLSQP",
        bounds=bounds,
        constraints=[constraint]
    )

    if not result.success:
        raise ValueError(result.message)

    allocation = dict(zip(channels, result.x))
    tolerance = 1e-6

    if abs(sum(result.x) - total_budget) > tolerance:
        raise ValueError("Optimizer allocation does not sum to the total budget.")

    for channel, budget in allocation.items():
        if budget < minimums[channel] - tolerance or budget > maximums[channel] + tolerance:
            raise ValueError(f"Optimizer allocation violates bounds for {channel}.")

    if not np.isfinite(result.x).all():
        raise ValueError("Optimizer returned non-finite values.")

    return allocation