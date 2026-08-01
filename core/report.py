"""
Formats an AllocationResult into a readable terminal report.
"""


def format_report(result, baseline=None):
    lines = []
    lines.append("=" * 72)
    lines.append("AD BUDGET OPTIMIZATION REPORT")
    lines.append("=" * 72)
    lines.append(f"Total budget: ${result.total_budget:,.2f}")
    if result.unallocated_budget > 1:
        lines.append(
            f"⚠ ${result.unallocated_budget:,.2f} could not be allocated — "
            f"every channel is at its maximum spend cap."
        )
    lines.append("")

    lines.append(f"{'Channel':<20}{'Spend':>14}{'Predicted Conversions':>26}")
    lines.append("-" * 60)
    for ch in result.allocation:
        spend = result.allocation[ch]
        conv = result.predicted_conversions[ch]
        lines.append(f"{ch:<20}{'$' + f'{spend:,.2f}':>14}{conv:>26.1f}")
    lines.append("-" * 60)
    lines.append(f"{'TOTAL':<20}{'$' + f'{sum(result.allocation.values()):,.2f}':>14}{result.total_conversions:>26.1f}")

    if baseline is not None:
        lines.append("")
        lines.append("Comparison vs. naive equal-split baseline:")
        lines.append(f"  Optimized total conversions: {result.total_conversions:.1f}")
        lines.append(f"  Naive equal-split conversions: {baseline.total_conversions:.1f}")
        improvement = (result.total_conversions - baseline.total_conversions) / baseline.total_conversions * 100
        lines.append(f"  Improvement: {improvement:+.1f}%")

    lines.append("=" * 72)
    return "\n".join(lines)
