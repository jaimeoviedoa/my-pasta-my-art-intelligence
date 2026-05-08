import json

from backend.cleaning import clean_sales_data
from backend.data_loader import load_sales_dataset
from backend.helpers import KPIS_OUTPUT_PATH, RestaurantDataError, ensure_outputs_dir, to_number


def _records_from_grouped(grouped_df):
    return grouped_df.to_dict(orient="records")


def generate_kpis(df, top_n=5):
    try:
        total_revenue = df["Revenue"].sum()
        average_order_revenue = df["Revenue"].mean()

        top_selling_menu_items = (
            df.groupby("Menu Item", as_index=False)
            .agg(quantity_sold=("Quantity", "sum"), revenue=("Revenue", "sum"))
            .sort_values(["quantity_sold", "revenue"], ascending=False)
            .head(top_n)
        )

        top_categories = (
            df.groupby("Category", as_index=False)
            .agg(quantity_sold=("Quantity", "sum"), revenue=("Revenue", "sum"))
            .sort_values("revenue", ascending=False)
            .head(top_n)
        )

        busiest_hours = (
            df.groupby("Hour", as_index=False)
            .agg(quantity_sold=("Quantity", "sum"), revenue=("Revenue", "sum"))
            .sort_values(["quantity_sold", "revenue"], ascending=False)
            .head(top_n)
        )

        payment_counts = df["Payment Method"].value_counts()
        most_used_payment_method = {
            "method": payment_counts.index[0],
            "transactions": int(payment_counts.iloc[0]),
            "share": to_number(payment_counts.iloc[0] / len(df), 4),
        }

        return {
            "total_revenue": to_number(total_revenue),
            "average_order_revenue": to_number(average_order_revenue),
            "top_selling_menu_items": _records_from_grouped(top_selling_menu_items),
            "top_categories": _records_from_grouped(top_categories),
            "busiest_hours": _records_from_grouped(busiest_hours),
            "most_used_payment_method": most_used_payment_method,
            "row_count": int(len(df)),
        }

    except Exception as exc:
        raise RestaurantDataError(
            stage="KPI generation",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause="The cleaned dataframe is missing expected analytical fields.",
            safest_fix="Run load_sales_dataset() and clean_sales_data() before KPI generation.",
        ) from exc


def save_kpis(kpis, output_path=KPIS_OUTPUT_PATH):
    ensure_outputs_dir()
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(kpis, file, indent=2)
    return output_path


def build_and_save_kpis():
    raw_df = load_sales_dataset()
    clean_df = clean_sales_data(raw_df)
    kpis = generate_kpis(clean_df)
    save_kpis(kpis)
    return kpis


if __name__ == "__main__":
    results = build_and_save_kpis()
    print(json.dumps(results, indent=2))
