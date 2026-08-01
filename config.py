"""
Central settings — default total budget and per-channel min/max
constraints. Change these here without touching the optimizer or
curve-fitting logic.
"""

DEFAULT_TOTAL_BUDGET = 50000  # in whatever currency your data uses

# Per-channel constraints: (minimum spend, maximum spend).
# Minimums model contractual/retainer commitments; maximums model
# a channel's realistic ceiling (e.g. audience size limits).
CHANNEL_CONSTRAINTS = {
    "Google Ads": (2000, 25000),
    "Facebook Ads": (1000, 20000),
    "Instagram Ads": (1000, 15000),
    "Email Marketing": (500, 5000),
    "LinkedIn Ads": (1000, 15000),
}

# Allocation granularity — the optimizer distributes budget in chunks
# of this size. Smaller = more precise, slower. Larger = faster, coarser.
ALLOCATION_STEP = 100

DATA_PATH = "data/sample_campaign_data.csv"
