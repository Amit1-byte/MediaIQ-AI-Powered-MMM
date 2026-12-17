import numpy as np
from scipy.optimize import minimize

def optimize_budget(
    response_functions,
    total_budget,
    minimums,
    maximums
):
    channels = list(response_functions.keys())
    if not channels:
        raise ValueError("At least one response function is required.")
    if total_budget <= 0:
        raise ValueError("Total budget must be positive.")
    for channel in channels:
        if channel not in minimums or channel not in maximums:
            raise ValueError(f"Missing minimum or maximum for {channel}.")
        if minimums[channel] < 0 or maximums[channel] < minimums[channel]:
            raise ValueError(f"Invalid bounds for {channel}.")
    if sum(minimums[c] for c in channels) > total_budget:
        raise ValueError("Minimum allocations exceed the total budget.")
    if sum(maximums[c] for c in channels) < total_budget:
        raise ValueError("Maximum allocations are below the total budget.")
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

    initial = np.array([total_budget / n for _ in channels])
    initial = np.clip(initial, [minimums[c] for c in channels], [maximums[c] for c in channels])
    remaining = total_budget - initial.sum()
    for index in range(n):
        channel = channels[index]
        if remaining > 0:
            increase = min(remaining, maximums[channel] - initial[index])
            initial[index] += increase
            remaining -= increase
        elif remaining < 0:
            decrease = min(-remaining, initial[index] - minimums[channel])
            initial[index] -= decrease
            remaining += decrease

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