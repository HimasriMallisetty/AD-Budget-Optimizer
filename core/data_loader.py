"""
Loads historical spend/conversion data and groups it by channel —
this is what the response curve fitter consumes.
"""
import csv
from collections import defaultdict


def load_campaign_data(csv_path):
    """
    Returns {channel_name: {"spend": [...], "conversions": [...]}}
    Raises FileNotFoundError with a clear message if the file's missing,
    and ValueError if a row is malformed, rather than failing silently.
    """
    data = defaultdict(lambda: {"spend": [], "conversions": []})

    try:
        with open(csv_path, "r", newline="") as f:
            reader = csv.DictReader(f)
            required_cols = {"channel", "spend", "conversions"}
            if not required_cols.issubset(reader.fieldnames or []):
                raise ValueError(
                    f"CSV must have columns {required_cols}, found {reader.fieldnames}"
                )

            for row_num, row in enumerate(reader, start=2):  # start=2: row 1 is the header
                channel = row["channel"].strip()
                try:
                    spend = float(row["spend"])
                    conversions = float(row["conversions"])
                except ValueError as exc:
                    raise ValueError(f"Row {row_num}: non-numeric spend/conversions ({row})") from exc

                data[channel]["spend"].append(spend)
                data[channel]["conversions"].append(conversions)

    except FileNotFoundError:
        raise FileNotFoundError(
            f"Campaign data file not found at '{csv_path}'. "
            f"Check the path in config.py, or generate sample data first."
        )

    if not data:
        raise ValueError(f"'{csv_path}' has no data rows.")

    return dict(data)
