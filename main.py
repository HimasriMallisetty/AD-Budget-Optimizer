"""
Ad Budget Optimizer — CLI entry point.

Usage:
    python main.py optimize [--budget AMOUNT]
    python main.py curves

'optimize' fits response curves from historical data and allocates
the budget to maximize predicted conversions.
'curves' just shows the fitted curve parameters per channel, without
running the optimizer — useful for sanity-checking the data.
"""
import argparse
import sys

import config
from core.data_loader import load_campaign_data
from core.response_curve import fit_response_curve
from core.optimizer import optimize_allocation, naive_equal_split
from core.report import format_report


def fit_all_curves():
    data = load_campaign_data(config.DATA_PATH)
    curves = {}
    for channel, points in data.items():
        curves[channel] = fit_response_curve(points["spend"], points["conversions"])
    return curves


def cmd_optimize(args):
    budget = args.budget or config.DEFAULT_TOTAL_BUDGET

    curves = fit_all_curves()
    result = optimize_allocation(curves, config.CHANNEL_CONSTRAINTS, budget)
    baseline = naive_equal_split(curves, config.CHANNEL_CONSTRAINTS, budget)

    print(format_report(result, baseline=baseline))


def cmd_curves(args):
    curves = fit_all_curves()
    print(f"{'Channel':<20}{'Ceiling (a)':>15}{'Scale (b)':>15}")
    print("-" * 50)
    for channel, (a, b) in curves.items():
        print(f"{channel:<20}{a:>15.1f}{b:>15.1f}")


def build_parser():
    parser = argparse.ArgumentParser(prog="ad-budget-optimizer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_opt = subparsers.add_parser("optimize", help="Allocate budget across channels")
    p_opt.add_argument("--budget", type=float, default=None, help="Total budget (defaults to config.py value)")
    p_opt.set_defaults(func=cmd_optimize)

    p_curves = subparsers.add_parser("curves", help="Show fitted response curve parameters")
    p_curves.set_defaults(func=cmd_curves)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
