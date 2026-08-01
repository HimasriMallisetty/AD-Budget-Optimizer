"""
Web front-end for the ad budget optimizer. Reuses core/ exactly as-is —
this file only handles HTTP requests and formatting data for the
templates. No optimization or curve-fitting logic is duplicated here.
"""
from flask import Flask, render_template, request

import config
from core.data_loader import load_campaign_data
from core.response_curve import fit_response_curve, predict_conversions
from core.optimizer import optimize_allocation, naive_equal_split

app = Flask(__name__)


def fit_all_curves():
    data = load_campaign_data(config.DATA_PATH)
    return {
        channel: fit_response_curve(points["spend"], points["conversions"])
        for channel, points in data.items()
    }


def build_sparkline_path(a, b, max_spend, width=120, height=32, num_points=24):
    """
    Samples the channel's actual fitted response curve from $0 to its max
    constraint and returns an SVG polyline "points" string — this is a
    real rendering of the math the optimizer used, not a decorative shape.
    """
    spends = [max_spend * i / (num_points - 1) for i in range(num_points)]
    conversions = [predict_conversions(s, a, b) for s in spends]

    max_conv = max(conversions) if max(conversions) > 0 else 1
    points = []
    for s, c in zip(spends, conversions):
        x = (s / max_spend) * width if max_spend > 0 else 0
        y = height - (c / max_conv) * height  # flip y: SVG origin is top-left
        points.append(f"{x:.1f},{y:.1f}")

    return " ".join(points)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", default_budget=config.DEFAULT_TOTAL_BUDGET)


@app.route("/optimize", methods=["POST"])
def optimize():
    try:
        budget = float(request.form.get("budget", config.DEFAULT_TOTAL_BUDGET))
        if budget <= 0:
            raise ValueError("Budget must be a positive number.")
    except ValueError:
        return render_template(
            "index.html",
            default_budget=config.DEFAULT_TOTAL_BUDGET,
            error="Enter a valid positive budget amount.",
        )

    curves = fit_all_curves()

    try:
        result = optimize_allocation(curves, config.CHANNEL_CONSTRAINTS, budget)
    except ValueError as exc:
        return render_template(
            "index.html",
            default_budget=config.DEFAULT_TOTAL_BUDGET,
            error=str(exc),
        )

    baseline = naive_equal_split(curves, config.CHANNEL_CONSTRAINTS, budget)

    improvement_pct = (
        (result.total_conversions - baseline.total_conversions) / baseline.total_conversions * 100
        if baseline.total_conversions > 0 else 0
    )

    channel_rows = []
    for channel, spend in result.allocation.items():
        a, b = curves[channel]
        _, max_spend = config.CHANNEL_CONSTRAINTS[channel]
        share_pct = (spend / budget * 100) if budget > 0 else 0

        channel_rows.append({
            "name": channel,
            "spend": spend,
            "conversions": result.predicted_conversions[channel],
            "share_pct": share_pct,
            "sparkline_points": build_sparkline_path(a, b, max_spend),
            "baseline_spend": baseline.allocation[channel],
            "baseline_conversions": baseline.predicted_conversions[channel],
        })

    # Sort rows by spend, highest first — most budget-significant channels lead
    channel_rows.sort(key=lambda r: r["spend"], reverse=True)

    return render_template(
        "results.html",
        budget=budget,
        channel_rows=channel_rows,
        total_conversions=result.total_conversions,
        baseline_conversions=baseline.total_conversions,
        improvement_pct=improvement_pct,
        unallocated=result.unallocated_budget,
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
