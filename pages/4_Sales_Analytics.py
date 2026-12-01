

# Import libraries for data handling, charts, and the Streamlit interface.
import pandas as pd
import plotly.express as px
import streamlit as st

# Import functions for sales calculations and analytics.
from utils.analytics import (
    average_order_value, build_analytics_frame, calculate_kpis, category_revenue,
    discount_analysis, filter_analytics_frame, payment_method_analysis,
    sales_growth_comparison, sales_period_summary,
)

# Import helpers for column mapping, data loading, and page styling.
from utils.column_mapping import detect_column_mapping
from utils.data_loader import MAPPING_KEY, get_uploaded_dataset, initialize_session_state
from utils.styles import CHART_PALETTE, apply_styles, render_empty_state, render_page_header, render_sidebar, style_plotly_figure


# Set up the page and apply the common dashboard design.
st.set_page_config(page_title="ShopPulse | Sales Analytics", page_icon="📈", layout="wide", initial_sidebar_state="expanded")
apply_styles()
initialize_session_state()
render_sidebar()

# Get the uploaded dataset and display the page heading.
dataframe = get_uploaded_dataset()
render_page_header("Analytics · Performance", "Sales Analytics", "Review sales movement, payment mix, growth, and period-level performance from the active dataset.")

# Show a message if no dataset has been uploaded.
if dataframe is None:
    render_empty_state("Upload a dataset to activate sales analytics", "Open Upload Data from the sidebar to load a CSV or Excel dataset.")
    st.stop()

# Detect column names and prepare the data for analysis.
mapping = st.session_state[MAPPING_KEY] or detect_column_mapping(dataframe)
st.session_state[MAPPING_KEY] = mapping
frame, info = build_analytics_frame(dataframe, mapping)
signature = str(st.session_state.get("shoppulse_dataset_signature", "active"))[-16:]

# Create filters for date, category, product, and payment method.
filter_columns = st.columns(4)
date_range = None
with filter_columns[0]:
    if info.get("date_column") and frame["__sp_order_date"].notna().any():
        dates = frame["__sp_order_date"].dropna()
        selected = st.date_input("Date range", (dates.min().date(), dates.max().date()), key=f"sales_dates_{signature}")
        if isinstance(selected, (tuple, list)) and len(selected) == 2:
            date_range = (selected[0], selected[1])
    else:
        st.caption("Date filter unavailable: map a valid Order Date column.")
with filter_columns[1]:
    category_column = info.get("category_column")
    categories = sorted(frame[category_column].dropna().astype(str).unique()) if category_column else []
    category = st.selectbox("Category", ["All categories", *categories], key=f"sales_category_{signature}") if category_column else None
with filter_columns[2]:
    product_column = info.get("product_column")
    product = st.text_input("Product", placeholder="Search product name or ID", key=f"sales_product_{signature}").strip() if product_column else ""
with filter_columns[3]:
    payment_column = info.get("payment_column")
    payments = sorted(frame[payment_column].dropna().astype(str).unique()) if payment_column else []
    payment = st.selectbox("Payment method", ["All payment methods", *payments], key=f"sales_payment_{signature}") if payment_column else None

# Apply the selected filters and calculate the main sales values.
filtered = filter_analytics_frame(frame, info, date_range, category, payment, product or None)
kpis = calculate_kpis(filtered, info)
aov = average_order_value(filtered, info)


# Format numbers and handle missing values before displaying them.
def fmt(value, money=False):
    if value is None or pd.isna(value):
        return "Not available"
    if money:
        return f"${float(value):,.2f}"
    return f"{float(value):,.2f}" if isinstance(value, float) and not value.is_integer() else f"{int(value):,}"


# Prepare the four main sales performance cards.
kpi_values = [
    ("Total Revenue", fmt(kpis["Total Revenue"], True), "Sum of valid revenue values.", "↗", ""),
    ("Total Orders", fmt(kpis["Total Orders"]), "Unique Order IDs in the filtered data.", "▤", "sp-card-icon--success"),
    ("Average Order Value", fmt(aov, True), "Revenue divided by unique orders.", "◌", "sp-card-icon--warning"),
    ("Total Units Sold", fmt(kpis["Total Products Sold"]), "Sum of valid Quantity values.", "▦", ""),
]

# Display the KPI cards on the dashboard.
cards = st.columns(4)
for column, (label, value, note, icon, icon_class) in zip(cards, kpi_values):
    with column:
        st.markdown(f'<div class="sp-card"><div class="sp-card-top"><div class="sp-card-icon {icon_class}">{icon}</div><div class="sp-card-label">{label}</div></div><div class="sp-card-value">{value}</div><div style="color:#A5A3AE;font-size:.78rem;margin-top:.5rem">{note}</div></div>', unsafe_allow_html=True)

st.write("")
st.subheader("Sales trend analysis")

# Let users choose the reporting period and sales metric.
trend_controls = st.columns(2)
with trend_controls[0]:
    aggregation = st.selectbox("Reporting period", ["Daily", "Weekly", "Monthly"], key=f"sales_aggregation_{signature}")
with trend_controls[1]:
    metric_options = ["Revenue", "Number of Orders", "Quantity Sold"]
    available_metrics = [m for m in metric_options if (m == "Revenue" and info.get("revenue_available")) or (m == "Number of Orders" and info.get("order_column")) or (m == "Quantity Sold" and info.get("quantity_available"))]
    metric = st.selectbox("Trend metric", available_metrics or ["Revenue"], key=f"sales_metric_{signature}")

# Create a summary based on the selected reporting period.
summary = sales_period_summary(filtered, info, aggregation)
if summary.empty:
    st.info("Time-based analysis is unavailable because no valid Order Date values remain after filtering.", icon="💡")
else:
    # Select the correct column and display the sales trend chart.
    metric_column = {"Revenue": "Total Revenue", "Number of Orders": "Unique Orders", "Quantity Sold": "Quantity Sold"}[metric]
    chart = px.line(summary, x="Period", y=metric_column, markers=True, template="plotly_white", color_discrete_sequence=["#4F46E5"], hover_data={metric_column: ":,.2f"})
    chart.update_traces(line={"color": "#4F46E5", "width": 3}, marker={"color": "#EC0A8F", "size": 7})
    chart.update_layout(xaxis_title=None, yaxis_title=metric)
    style_plotly_figure(chart, height=390)
    st.plotly_chart(chart, use_container_width=True)

# Compare current revenue with the previous equivalent period.
growth = sales_growth_comparison(filtered, info, date_range)
if growth.get("available"):
    st.metric("Revenue growth vs previous equivalent period", f"{growth['growth_percentage']:.2f}%", help=f"Current: {growth['current_label']} · Previous: {growth['previous_label']}")
else:
    st.caption(growth.get("message", "Growth comparison is unavailable."))

# Show how much revenue each product category generates.
st.subheader("Revenue by category")
category_data = category_revenue(filtered, info)
if category_data.empty:
    st.info("Revenue by category is unavailable because Category or valid revenue is not mapped.", icon="💡")
else:
    chart = px.bar(category_data, x="Category", y="Revenue", text_auto=".2f", template="plotly_white", color="Category", color_discrete_sequence=CHART_PALETTE, hover_data={"Revenue": ":,.2f"})
    chart.update_layout(xaxis_title=None, yaxis_title="Revenue")
    style_plotly_figure(chart, height=350)
    st.plotly_chart(chart, use_container_width=True)

# Analyze orders and revenue for each payment method.
st.subheader("Payment method analysis")
payment_result = payment_method_analysis(filtered, info)
if not payment_result.get("available"):
    st.info(payment_result["message"], icon="💡")
else:
    payment_data = payment_result["summary"]
    left, right = st.columns(2)
    with left:
        # Display the share of orders made through each payment method.
        donut = px.pie(payment_data, names="Payment Method", values="Unique Orders", hole=.58, template="plotly_white", color_discrete_sequence=["#4F46E5", "#EC0A8F", "#14B8A6", "#F4B740", "#8E82C9"])
        style_plotly_figure(donut, height=350)
        st.plotly_chart(donut, use_container_width=True)
    with right:
        # Compare revenue generated by different payment methods.
        revenue_data = payment_data.dropna(subset=["Revenue"]).sort_values("Revenue", ascending=False)
        if revenue_data.empty:
            st.info("Revenue attribution is unavailable for payment methods.", icon="💡")
        else:
            chart = px.bar(revenue_data, x="Payment Method", y="Revenue", text_auto=".2f", template="plotly_white", color="Payment Method", color_discrete_sequence=["#14B8A6", "#4F46E5", "#EC0A8F", "#F4B740"], hover_data={"Revenue": ":,.2f"})
            style_plotly_figure(chart, height=350)
            st.plotly_chart(chart, use_container_width=True)

# Display sales results for each selected reporting period.
st.subheader("Sales performance table")
if summary.empty:
    st.info("No reporting periods match the current filters.", icon="💡")
else:
    formatters = {c: "{:,.2f}" for c in ["Quantity Sold", "Total Revenue", "Average Order Value"] if c in summary.columns}
    st.dataframe(summary.style.format(formatters), use_container_width=True, hide_index=True, height=360)

# Show revenue before and after discounts, along with the average discount.
st.subheader("Discount analysis")
discount = discount_analysis(filtered, info)
if not discount.get("available"):
    st.info(discount["message"], icon="💡")
else:
    discount_cols = st.columns(3)
    discount_cols[0].metric("Revenue before discount", f"${discount['before']:,.2f}")
    discount_cols[1].metric("Revenue after discount", f"${discount['after']:,.2f}")
    discount_cols[2].metric("Average discount", f"{discount['average_discount_percent']:.2f}%")
    st.caption(f"Discount values were interpreted as {discount['format']} values. Savings shown are gross revenue less recorded revenue.")
