import numpy as np
import pandas as pd

from backend.helpers import (
    NUMERIC_COLUMNS,
    RestaurantDataError,
    TEXT_COLUMNS,
    validate_required_columns,
)


def _clean_text_column(series):
    return series.astype("string").str.strip().replace("", np.nan).fillna("Unknown")


def _clean_numeric_column(series, column_name):
    converted = pd.to_numeric(series, errors="coerce")
    invalid_count = converted.isna().sum() - series.isna().sum()

    if invalid_count > 0:
        raise RestaurantDataError(
            stage="numeric formatting",
            error=f"Column '{column_name}' contains {int(invalid_count)} non-numeric values.",
            likely_cause="A numeric field contains text, currency symbols, or malformed values.",
            safest_fix=(
                f"Clean the '{column_name}' column in the source workbook so every populated "
                "cell is numeric."
            ),
        )

    return converted.fillna(0)


def clean_sales_data(df):
    """Return a clean dataframe with derived Hour and Weekday fields for analytics."""
    try:
        validate_required_columns(df)
        clean_df = df.copy()

        parsed_dates = pd.to_datetime(clean_df["Date"], errors="coerce")
        bad_dates = parsed_dates.isna().sum() - clean_df["Date"].isna().sum()
        if bad_dates > 0:
            raise RestaurantDataError(
                stage="date parsing",
                error=f"Column 'Date' contains {int(bad_dates)} invalid date values.",
                likely_cause="At least one Date value is not a valid calendar date.",
                safest_fix="Correct invalid Date cells in the workbook using YYYY-MM-DD format.",
            )

        parsed_times = pd.to_datetime(clean_df["Time"], format="%I:%M %p", errors="coerce")
        bad_times = parsed_times.isna().sum() - clean_df["Time"].isna().sum()
        if bad_times > 0:
            raise RestaurantDataError(
                stage="time formatting",
                error=f"Column 'Time' contains {int(bad_times)} invalid time values.",
                likely_cause="At least one Time value is not readable as a time of day.",
                safest_fix="Correct invalid Time cells in the workbook using values like 03:48 AM.",
            )

        for column in TEXT_COLUMNS:
            clean_df[column] = _clean_text_column(clean_df[column])

        for column in NUMERIC_COLUMNS:
            clean_df[column] = _clean_numeric_column(clean_df[column], column)

        clean_df["Quantity"] = clean_df["Quantity"].round().astype(int)
        clean_df["Date"] = parsed_dates.dt.date
        clean_df["Time"] = parsed_times.dt.strftime("%H:%M")
        clean_df["Hour"] = parsed_times.dt.hour.astype(int)
        clean_df["Weekday"] = parsed_dates.dt.day_name()

        return clean_df

    except RestaurantDataError:
        raise
    except Exception as exc:
        raise RestaurantDataError(
            stage="cleaning",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause="An unexpected value or dataframe shape interrupted cleaning.",
            safest_fix="Inspect the source workbook for malformed rows and rerun the pipeline.",
        ) from exc
