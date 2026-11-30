# ShopPulse

ShopPulse is a local web dashboard for understanding e-commerce sales and customer behaviour.

You upload a CSV or Excel file, and ShopPulse calculates charts, summaries, customer metrics, product performance, sales results, business insights, and downloadable reports from that file.

The application does not use artificial intelligence, machine learning, or external APIs.

## What ShopPulse can do

### Upload and validate data

The Upload Data page accepts CSV and Excel files (`.csv`, `.xlsx`, and `.xls`). It shows row and column counts, missing values, duplicates, data types, the first 20 records, a dataset summary, detected mappings, and validation warnings.

Validation is non-destructive. The original uploaded data is never silently deleted or changed.

### Interactive Dashboard

The Dashboard provides a compact overview with:

- Total Revenue
- Total Orders
- Total Customers
- Average Order Value
- Products Sold
- Revenue over time
- Revenue by category
- Top products
- Order distribution
- Customer purchase frequency
- Sales summary

Available filters include date range, category, product, customer, and payment method. Filters update the dashboard using the active dataset.

### Product Analytics

Product Analytics calculates unique products, best-selling products by quantity, highest-revenue products, revenue per product, category performance, and product performance tables.

Product Name is preferred. Product ID is used as a fallback when Product Name is unavailable.

### Customer Analytics

Customer Analytics calculates unique customers, average spending, average orders, repeat customer rate, purchase frequency, top customers, spending distribution, and customer performance tables.

It also includes basic rule-based RFM analysis:

- Recency: how recently a customer purchased
- Frequency: how many unique orders they placed
- Monetary: how much revenue they generated

RFM groups use transparent score rules. No machine learning or customer clustering is used.

### Sales Analytics

Sales Analytics provides total revenue, total orders, average order value, total units sold, daily/weekly/monthly trends, revenue by category, payment method analysis, period comparisons, sales tables, and discount analysis when the discount format is understood.

### Business Insights

Business Insights creates rule-based observations from the uploaded data, such as strongest revenue period, revenue movement, highest-performing products, repeat customer percentage, leading category, most-used payment method, and discount comparisons.

Every insight is calculated from the dataset. If a required column is missing, ShopPulse explains why the insight is unavailable instead of inventing a result.

### Reports and Exports

The Reports page creates local downloads from the current filtered data:

- PDF business report
- Formatted Excel workbook
- Sales summary CSV
- Product performance CSV
- Customer performance CSV
- Business insights CSV

The Excel workbook can include Executive Summary, Sales Summary, Product Performance, Category Performance, Customer Performance, RFM Analysis, and Business Insights sheets. Unavailable analysis is omitted rather than fabricated.

## Libraries used

- **Python** — the main programming language.
- **Streamlit** — creates the local web pages, controls, filters, tables, and downloads.
- **Pandas** — reads datasets and performs filtering, grouping, validation, and calculations.
- **NumPy** — supports safe numerical calculations and missing-value handling.
- **Plotly** — creates interactive charts with hover, zoom, and responsive controls.
- **OpenPyXL and XLRD** — read Excel workbook formats.
- **ReportLab** — creates local PDF reports.
- **XlsxWriter** — creates formatted Excel workbooks.

## Project structure

```text
shop pulse/
├── app.py                         # Main Dashboard
├── requirements.txt               # Required Python libraries
├── README.md                      # Project documentation
├── .streamlit/
│   └── config.toml                # Global Streamlit theme settings
├── assets/
│   └── synthetic_ecommerce_test.csv
├── pages/
│   ├── 1_Upload_Data.py           # Upload, mapping, and validation
│   ├── 2_Product_Analytics.py     # Product analysis
│   ├── 3_Customer_Analytics.py    # Customer and RFM analysis
│   ├── 4_Sales_Analytics.py       # Sales analysis
│   ├── 5_Business_Insights.py     # Rule-based business findings
│   └── 6_Reports.py               # PDF, Excel, and CSV exports
└── utils/
    ├── analytics.py               # Shared calculations and chart data
    ├── column_mapping.py          # Automatic and manual column mapping
    ├── data_cleaning.py           # Validation and data profiling
    ├── data_loader.py             # File loading and session state
    ├── insights.py                # Rule-based business insights
    ├── reports.py                 # PDF, Excel, and CSV generation
    └── styles.py                  # Shared theme, sidebar, and chart styling
```

## Installation

Open PowerShell in the project folder:

```powershell
cd "D:\shop pulse"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks environment activation, run the application directly with the virtual environment Python:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Run ShopPulse

The exact command is:

```powershell
streamlit run app.py
```

Then open `http://localhost:8501` in your browser.

## How to use the application

1. Open Upload Data.
2. Upload a CSV or Excel dataset.
3. Review the detected column mappings.
4. Correct mappings manually if required.
5. Review validation warnings.
6. Open Dashboard or any analytics page.
7. Apply filters as needed.
8. Open Reports to download filtered results.

The uploaded dataset is kept in Streamlit session state, so it remains available while moving between pages in the same browser session.

## Calculation rules

- Total Orders counts unique Order IDs.
- Total Customers counts unique Customer IDs.
- Products Sold sums valid Quantity values.
- Revenue uses a mapped Revenue, Sales Amount, or Total Amount field when available.
- If no revenue field exists, revenue can be calculated as Quantity × Unit Price.
- Discounts are applied only when their format is clearly understood as a fraction or percentage.
- Repeated order-level revenue values are allocated to avoid double-counting.
- Invalid numeric and date values are reported during validation and do not create invented results.

## Design and interaction

ShopPulse uses a light glassmorphism-inspired interface with ambient lavender and indigo gradients, frosted cards, rounded borders, soft shadows, and Indigo/Violet/Sky/Emerald/Amber chart colors.

The Dashboard uses a compact Bento-style layout. Plotly charts support hover tooltips, zooming, and interactive controls. Sidebar links and buttons use subtle hover transitions. The design keeps animation lightweight so the dashboard stays responsive with larger datasets.

Future visual enhancements can include gentle card hover motion, animated chart entrances, and loading transitions without changing analytical calculations.

## Important limitations

- This is a local application.
- No external services or APIs are required.
- Profit cannot be calculated unless cost data is provided.
- Discount analysis is disabled when discount semantics are ambiguous.
- RFM analysis requires Customer ID, Order ID, Order Date, and revenue.
- Payment revenue analysis is limited when one order contains multiple payment methods.
- Available insights depend on the columns present in the uploaded dataset.
