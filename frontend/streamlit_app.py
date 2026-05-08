import sys

import streamlit as st

PROJECT_ROOT = __file__.split("frontend")[0].rstrip("\\/")
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.cleaning import clean_sales_data
from backend.data_loader import load_sales_dataset
from backend.helpers import BRIEF_OUTPUT_PATH, RestaurantDataError, to_currency
from backend.insights import (
    create_category_distribution_chart,
    create_daily_brief,
    create_payment_method_chart,
    create_revenue_by_hour_chart,
    generate_operational_insights,
)
from backend.kpis import generate_kpis


st.set_page_config(page_title="My Pasta My Art Intelligence", layout="wide")

st.title("My Pasta My Art Intelligence")
st.caption("Backend validation dashboard")


@st.cache_data(show_spinner=False)
def load_dashboard_data():
    raw_df = load_sales_dataset()
    clean_df = clean_sales_data(raw_df)
    kpis = generate_kpis(clean_df)
    operational_insights = generate_operational_insights(clean_df)
    return clean_df, kpis, operational_insights


try:
    df, kpis, operational_insights = load_dashboard_data()

    card_1, card_2, card_3, card_4 = st.columns(4)
    card_1.metric("Revenue", to_currency(kpis["total_revenue"]))
    card_2.metric("Avg Order", to_currency(kpis["average_order_revenue"]))
    card_3.metric("Top Category", kpis["top_categories"][0]["Category"])
    card_4.metric("Payment", kpis["most_used_payment_method"]["method"])

    st.divider()

    chart_1, chart_2 = st.columns(2)
    with chart_1:
        st.plotly_chart(create_revenue_by_hour_chart(df), use_container_width=True)
    with chart_2:
        st.plotly_chart(create_category_distribution_chart(df), use_container_width=True)

    st.plotly_chart(create_payment_method_chart(df), use_container_width=True)

    st.subheader("Daily Restaurant Brief")
    if BRIEF_OUTPUT_PATH.exists():
        st.text(BRIEF_OUTPUT_PATH.read_text(encoding="utf-8"))
    else:
        st.text(create_daily_brief(kpis, operational_insights))

except RestaurantDataError as exc:
    st.error(str(exc))
    st.stop()

