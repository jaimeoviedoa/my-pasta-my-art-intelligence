import json

import pandas as pd

from backend.cleaning import clean_sales_data
from backend.data_loader import load_sales_dataset
from backend.helpers import (
    BRIEF_OUTPUT_PATH,
    KPIS_OUTPUT_PATH,
    RestaurantDataError,
    WEEKDAY_ORDER,
    ensure_outputs_dir,
    to_currency,
    to_number,
)
from backend.kpis import generate_kpis, save_kpis


def revenue_by_hour(df):
    return (
        df.groupby("Hour", as_index=False)["Revenue"]
        .sum()
        .sort_values("Hour")
        .rename(columns={"Revenue": "revenue"})
    )


def revenue_by_weekday(df):
    weekly = (
        df.groupby("Weekday", as_index=False)["Revenue"]
        .sum()
        .rename(columns={"Revenue": "revenue"})
    )
    weekly["Weekday"] = pd.Categorical(weekly["Weekday"], WEEKDAY_ORDER, ordered=True)
    return weekly.sort_values("Weekday")


def quantity_sold_by_category(df):
    return (
        df.groupby("Category", as_index=False)["Quantity"]
        .sum()
        .sort_values("Quantity", ascending=False)
        .rename(columns={"Quantity": "quantity_sold"})
    )


def payment_method_breakdown(df):
    return (
        df.groupby("Payment Method", as_index=False)
        .size()
        .rename(columns={"size": "transactions"})
        .sort_values("transactions", ascending=False)
    )


def _service_period(hour):
    if 6 <= hour <= 10:
        return "breakfast"
    if 11 <= hour <= 15:
        return "lunch"
    if 16 <= hour <= 22:
        return "dinner"
    return "late-night"


def generate_operational_insights(df):
    try:
        hourly = revenue_by_hour(df)
        weekday = revenue_by_weekday(df)
        category_qty = quantity_sold_by_category(df)

        peak_hour = int(hourly.sort_values("revenue", ascending=False).iloc[0]["Hour"])
        peak_category = str(category_qty.iloc[0]["Category"])

        period_revenue = df.assign(ServicePeriod=df["Hour"].apply(_service_period))
        top_period = (
            period_revenue.groupby("ServicePeriod")["Revenue"]
            .sum()
            .sort_values(ascending=False)
            .index[0]
        )

        daily_revenue = df.groupby("Date", as_index=False).agg(
            revenue=("Revenue", "sum"),
            weekday=("Weekday", "first"),
        )
        daily_revenue["is_weekend"] = daily_revenue["weekday"].isin(["Saturday", "Sunday"])
        weekend_avg = daily_revenue.loc[daily_revenue["is_weekend"], "revenue"].mean()
        weekday_avg = daily_revenue.loc[~daily_revenue["is_weekend"], "revenue"].mean()

        if weekend_avg > weekday_avg:
            demand_insight = "Weekend sales outperform weekdays."
        else:
            demand_insight = "Weekday sales currently outperform weekends."

        return {
            "revenue_by_hour": hourly.to_dict(orient="records"),
            "revenue_by_weekday": weekday.to_dict(orient="records"),
            "quantity_sold_by_category": category_qty.to_dict(orient="records"),
            "insights": [
                f"{top_period.title()} hours generate the highest revenue.",
                demand_insight,
                f"{peak_category} leads quantity sold by category.",
                f"The single strongest revenue hour is {peak_hour:02d}:00.",
            ],
            "recommendation": (
                f"Protect staffing and prep around {peak_hour:02d}:00, then test a focused "
                f"{peak_category.lower()} upsell during the strongest service window."
            ),
            "weekend_average_revenue": to_number(weekend_avg),
            "weekday_average_revenue": to_number(weekday_avg),
        }

    except Exception as exc:
        raise RestaurantDataError(
            stage="sales insights",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause="The cleaned dataframe could not be grouped into operational views.",
            safest_fix="Confirm clean_sales_data() completed and produced Hour and Weekday fields.",
        ) from exc


def create_revenue_by_hour_chart(df):
    try:
        import plotly.express as px

        hourly = revenue_by_hour(df)
        return px.line(hourly, x="Hour", y="revenue", markers=True, title="Revenue by Hour")
    except Exception as exc:
        raise RestaurantDataError(
            stage="chart generation",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause="Plotly could not build the revenue by hour chart from grouped data.",
            safest_fix="Verify the cleaned dataframe has numeric Revenue values and integer Hour values.",
        ) from exc


def create_category_distribution_chart(df):
    try:
        import plotly.express as px

        category_qty = quantity_sold_by_category(df)
        return px.bar(
            category_qty,
            x="Category",
            y="quantity_sold",
            title="Quantity Sold by Category",
        )
    except Exception as exc:
        raise RestaurantDataError(
            stage="chart generation",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause="Plotly could not build the category chart from grouped data.",
            safest_fix="Verify Category values exist and Quantity values are numeric.",
        ) from exc


def create_payment_method_chart(df):
    try:
        import plotly.express as px

        payments = payment_method_breakdown(df)
        return px.bar(
            payments,
            x="Payment Method",
            y="transactions",
            title="Payment Method Breakdown",
        )
    except Exception as exc:
        raise RestaurantDataError(
            stage="chart generation",
            error=f"{type(exc).__name__}: {exc}",
            likely_cause="Plotly could not build the payment method chart from grouped data.",
            safest_fix="Verify Payment Method values exist in the source workbook.",
        ) from exc


def create_daily_brief(kpis, operational_insights):
    top_category = kpis["top_categories"][0]["Category"]
    most_used_payment = kpis["most_used_payment_method"]["method"]
    insights = operational_insights["insights"]

    return (
        "Daily Restaurant Intelligence\n\n"
        "Performance\n"
        f"- Revenue: {to_currency(kpis['total_revenue'])}\n"
        f"- Avg Order: {to_currency(kpis['average_order_revenue'])}\n"
        f"- Top Category: {top_category}\n"
        f"- Most Used Payment Method: {most_used_payment}\n\n"
        "Operations\n"
        f"- {insights[0]}\n"
        f"- {insights[1]}\n"
        f"- {insights[3]}\n\n"
        "Recommendation\n"
        f"{operational_insights['recommendation']}\n"
    )


def save_daily_brief(brief, output_path=BRIEF_OUTPUT_PATH):
    ensure_outputs_dir()
    with output_path.open("w", encoding="utf-8") as file:
        file.write(brief)
    return output_path


def build_outputs():
    raw_df = load_sales_dataset()
    clean_df = clean_sales_data(raw_df)
    kpis = generate_kpis(clean_df)
    operational_insights = generate_operational_insights(clean_df)
    brief = create_daily_brief(kpis, operational_insights)

    save_kpis(kpis, KPIS_OUTPUT_PATH)
    save_daily_brief(brief, BRIEF_OUTPUT_PATH)

    return {
        "kpis": kpis,
        "operational_insights": operational_insights,
        "daily_brief": brief,
    }


if __name__ == "__main__":
    outputs = build_outputs()
    print(json.dumps(outputs["kpis"], indent=2))
    print()
    print(outputs["daily_brief"])
