from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
DATASET_PATH = WORKSPACE_ROOT / "Dataset" / "large_italian_restaurant_sales.xlsx"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
KPIS_OUTPUT_PATH = OUTPUTS_DIR / "kpis.json"
BRIEF_OUTPUT_PATH = OUTPUTS_DIR / "daily_brief.txt"

REQUIRED_COLUMNS = [
    "Date",
    "Time",
    "Menu Item",
    "Category",
    "Quantity",
    "Price (per item)",
    "Revenue",
    "Payment Method",
    "Customer Type",
]

NUMERIC_COLUMNS = ["Quantity", "Price (per item)", "Revenue"]
TEXT_COLUMNS = ["Menu Item", "Category", "Payment Method", "Customer Type"]
WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


class RestaurantDataError(Exception):
    """Fail-fast exception for dataset and analytics validation."""

    def __init__(self, stage, error, likely_cause, safest_fix):
        self.stage = stage
        self.error = error
        self.likely_cause = likely_cause
        self.safest_fix = safest_fix
        super().__init__(self._format_message())

    def _format_message(self):
        return (
            f"STOP: {self.stage} failed.\n"
            f"Exact error: {self.error}\n"
            f"Likely cause: {self.likely_cause}\n"
            f"Safest fix: {self.safest_fix}"
        )


def validate_required_columns(df):
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise RestaurantDataError(
            stage="column detection",
            error=f"Missing required columns: {missing}",
            likely_cause=(
                "The workbook schema does not match the expected restaurant sales schema."
            ),
            safest_fix=(
                "Update the Excel headers to match the real required column names exactly, "
                "or update REQUIRED_COLUMNS after confirming the workbook schema."
            ),
        )


def ensure_outputs_dir():
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)


def to_currency(value):
    return f"EUR {value:,.2f}"


def to_number(value, decimals=2):
    return round(float(value), decimals)

