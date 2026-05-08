# My Pasta My Art Restaurant Intelligence

This is the first backend foundation for a lightweight restaurant intelligence demo.

The project uses only the local workbook:

`C:\Jaime\4. Restaurante\Dataset\large_italian_restaurant_sales.xlsx`

## Structure

```text
restaurant-intelligence/
├── data/
├── backend/
│   ├── data_loader.py
│   ├── cleaning.py
│   ├── kpis.py
│   ├── insights.py
│   └── helpers.py
├── outputs/
│   ├── kpis.json
│   └── daily_brief.txt
├── frontend/
│   └── streamlit_app.py
├── requirements.txt
└── README.md
```

## Dataset Schema

The workbook is validated against the real detected column names:

- `Date`
- `Time`
- `Menu Item`
- `Category`
- `Quantity`
- `Price (per item)`
- `Revenue`
- `Payment Method`
- `Customer Type`

Note: the actual workbook uses `Price (per item)`, not `Price`.

## Generate Outputs

From the project folder:

```powershell
python -m backend.insights
```

This writes:

- `outputs/kpis.json`
- `outputs/daily_brief.txt`

## Run Validation Dashboard

```powershell
streamlit run frontend/streamlit_app.py
```

The Streamlit app is intentionally minimal. It validates the backend pipeline and shows KPI cards, hourly revenue, category distribution, payment method breakdown, and the daily restaurant brief.

## Fail-Safe Behavior

The backend stops immediately with a clear message if loading, column validation, cleaning, date parsing, time parsing, KPI generation, insight generation, or chart generation fails.
