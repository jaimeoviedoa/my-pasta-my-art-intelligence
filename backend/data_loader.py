import pandas as pd

from backend.helpers import DATASET_PATH, RestaurantDataError, validate_required_columns


def load_sales_dataset(dataset_path=DATASET_PATH):
    """Load the local restaurant sales workbook and validate its schema."""
    try:
        if not dataset_path.exists():
            raise FileNotFoundError(str(dataset_path))

        df = pd.read_excel(dataset_path)

        if df.empty:
            raise ValueError("Workbook loaded successfully but contains zero rows.")

        validate_required_columns(df)
        return df

    except RestaurantDataError:
        raise
    except Exception as exc:
        raise RestaurantDataError(
            stage="dataset loading",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause=(
                "The Excel file path, workbook format, or pandas Excel engine is unavailable."
            ),
            safest_fix=(
                "Confirm the file exists at Dataset/large_italian_restaurant_sales.xlsx "
                "and that pandas can read .xlsx files in the active Python environment."
            ),
        ) from exc


if __name__ == "__main__":
    sales = load_sales_dataset()
    print(f"Loaded {len(sales):,} rows from {DATASET_PATH}")

