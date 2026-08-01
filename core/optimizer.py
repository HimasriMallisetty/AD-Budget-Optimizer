"""
Allocates a total budget across channels to maximize total predicted
conversions, respecting each channel's (min, max) spend constraints.

The algorithm: start every channel at its minimum required spend, then
repeatedly hand the next chunk of budget to whichever channel currently
has the HIGHEST MARGINAL RETURN (the most additional conversions per
next dollar) — skipping any channel that's already hit its max.

Why this works (and is provably optimal, not just a reasonable
heuristic): each channel's response curve is concave — diminishing
returns — so a channel's marginal return only ever decreases as you
spend more on it. Always feeding the next dollar to whichever channel
currently has the single highest marginal return is the classic
"greedy is optimal" result for maximizing a sum of separable concave
functions under a linear budget constraint. At the final allocation,
every channel that isn't pinned at its min or max ends up with
approximately EQUAL marginal return — which is the textbook condition
for an optimal budget split.
"""
import config
from core.response_curve import marginal_return, predict_conversions


class AllocationResult:
    def __init__(self, allocation, predicted_conversions, total_conversions,
                 unallocated_budget, total_budget):
        self.allocation = allocation                    # {channel: spend}
        self.predicted_conversions = predicted_conversions  # {channel: conversions}
        self.total_conversions = total_conversions
        self.unallocated_budget = unallocated_budget     # >0 only if every channel hit its max
        self.total_budget = total_budget


def optimize_allocation(channel_curves, constraints, total_budget, step=None):
    """
    channel_curves: {channel: (a, b)} — fitted response curve params
    constraints: {channel: (min_spend, max_spend)}
    total_budget: total amount to allocate
    step: allocation granularity (defaults to config.ALLOCATION_STEP)
    """
    step = step or config.ALLOCATION_STEP

    missing = set(channel_curves) - set(constraints)
    if missing:
        raise ValueError(f"No spend constraints defined for channel(s): {missing}")

    min_total = sum(constraints[ch][0] for ch in channel_curves)
    if min_total > total_budget:
        raise ValueError(
            f"Infeasible: minimum required spend across channels (${min_total:,.0f}) "
            f"exceeds total budget (${total_budget:,.0f})."
        )

    # Start every channel at its minimum
    allocation = {ch: constraints[ch][0] for ch in channel_curves}
    remaining_budget = total_budget - min_total

    # Greedily hand out the rest, one step at a time, to whoever has the
    # best marginal return right now
    while remaining_budget > 1e-9:
        best_channel = None
        best_marginal = -1.0

        for ch, (a, b) in channel_curves.items():
            _, max_spend = constraints[ch]
            if allocation[ch] >= max_spend - 1e-9:
                continue  # this channel is maxed out, skip it

            mr = marginal_return(allocation[ch], a, b)
            if mr > best_marginal:
                best_marginal = mr
                best_channel = ch

        if best_channel is None:
            # every channel is at its max — remaining budget can't be spent
            break

        _, max_spend = constraints[best_channel]
        increment = min(step, remaining_budget, max_spend - allocation[best_channel])
        allocation[best_channel] += increment
        remaining_budget -= increment

    predicted = {
        ch: predict_conversions(spend, *channel_curves[ch])
        for ch, spend in allocation.items()
    }
    total_conversions = sum(predicted.values())

    return AllocationResult(
        allocation=allocation,
        predicted_conversions=predicted,
        total_conversions=total_conversions,
        unallocated_budget=remaining_budget,
        total_budget=total_budget,
    )


def naive_equal_split(channel_curves, constraints, total_budget):
    """
    A naive baseline: split the budget equally across channels (clipped
    to each channel's min/max). Used to show the optimizer's actual
    value-add — if it doesn't beat this, something's wrong.
    """
    channels = list(channel_curves.keys())
    equal_share = total_budget / len(channels)

    allocation = {}
    for ch in channels:
        min_spend, max_spend = constraints[ch]
        allocation[ch] = max(min_spend, min(equal_share, max_spend))

    predicted = {
        ch: predict_conversions(spend, *channel_curves[ch])
        for ch, spend in allocation.items()
    }
    total_conversions = sum(predicted.values())

    return AllocationResult(
        allocation=allocation,
        predicted_conversions=predicted,
        total_conversions=total_conversions,
        unallocated_budget=total_budget - sum(allocation.values()),
        total_budget=total_budget,
    )
