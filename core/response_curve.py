"""
Fits a saturating "diminishing returns" curve to each channel's
historical spend/conversion data:

    conversions(spend) = a * (1 - exp(-spend / b))

  a = the ceiling — conversions this channel approaches as spend -> infinity
  b = the scale — how much spend it takes to get meaningfully close to
      that ceiling. Smaller b means the channel saturates faster (gets
      efficient at low spend, then plateaus); larger b means it keeps
      paying off further into higher spend.

This shape is a standard, well-behaved way to model ad response curves:
it's concave (each additional dollar returns less than the last one did),
which is both realistic and exactly the property the optimizer in
optimizer.py depends on mathematically.
"""
import numpy as np
from scipy.optimize import curve_fit


def _saturating_curve(spend, a, b):
    return a * (1 - np.exp(-spend / b))


def fit_response_curve(spend_list, conversions_list):
    """
    Returns (a, b) fitted parameters for one channel.
    Raises RuntimeError with a clear message if fitting fails to converge
    (e.g. too little or too noisy data) rather than returning garbage silently.
    """
    spend = np.array(spend_list, dtype=float)
    conversions = np.array(conversions_list, dtype=float)

    if len(spend) < 3:
        raise RuntimeError(
            f"Need at least 3 historical data points to fit a curve, got {len(spend)}."
        )

    # Reasonable starting guesses: ceiling near the max observed conversions,
    # scale near the midpoint of observed spend — helps curve_fit converge
    # instead of wandering, especially on noisy real-world data.
    initial_guess = [max(conversions) * 1.2, np.median(spend)]

    try:
        params, _ = curve_fit(
            _saturating_curve, spend, conversions,
            p0=initial_guess,
            bounds=([1e-6, 1e-6], [np.inf, np.inf]),  # a, b must both be positive
            maxfev=5000,
        )
    except RuntimeError as exc:
        raise RuntimeError(f"Curve fitting failed to converge: {exc}") from exc

    a, b = params
    return float(a), float(b)


def predict_conversions(spend, a, b):
    """Predicted conversions at a given spend level, for this channel's fitted curve."""
    return _saturating_curve(spend, a, b)


def marginal_return(spend, a, b):
    """
    The derivative of the response curve at this spend level — i.e. how many
    additional conversions the NEXT dollar spent would produce. This is what
    the optimizer actually compares across channels to decide where each
    incremental dollar should go.
    """
    return (a / b) * np.exp(-spend / b)
