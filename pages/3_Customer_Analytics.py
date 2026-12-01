
# Import libraries for charts and dashboard development.
import plotly.express as px
import streamlit as st

# Import functions for customer analysis and data filtering.
from utils.analytics import (
    build_analytics_frame,
    customer_kpis,
    customer_performance,
    customer_purchase_frequency,
    filter_analytics_frame,
)

# Import functions for automatic column detection and data loading.
from utils.column_mapping import detect_column_mapping
from utils.data_loader import MAPPING_KEY, get_uploaded_dataset, initialize_session_state

# Import functions for page styling and chart design.
from utils.styles import CHART_PALETTE, apply_styles, render_empty_state, render_page_header, render_sidebar, style_plotly_figure


# Configure the customer analytics page.
st.set_page_config(page_title="ShopPulse | Customer Analytics", page_icon="👥", layout="wide", initial_sidebar_state="expanded")

# Apply styles and initialize the dashboard.
apply_styles()
initialize_session_state()
render_sidebar()


# Load the uploaded dataset.
dataframe = get_uploaded_dataset()

# Show a message if no dataset is uploaded.
if dataframe is None:
    render_page_header(
        "Analytics · Audience",
        "Customer Analytics",
        "Understand customer activity, purchasing behaviour, and customer value.",
    )
    render_empty_state(
        "Upload a dataset to activate customer analytics",
        "Open Upload Data from the sidebar to load a dataset with a mapped Customer ID.",
    )
    st.stop()


# Detect column mapping if it is not already available.
mapping = st.session_state[MAPPING_KEY]
if not mapping:
    mapping = detect_column_mapping(dataframe)
    st.session_state[MAPPING_KEY] = mapping


# Prepare the dataset for customer analysis.
analytics_frame, analytics_info = build_analytics_frame(dataframe, mapping)

# Display the page heading and description.
render_page_header(
    "Analytics · Audience",
    "Customer Analytics",
    "Measure customer value and loyalty using the active dataset and selected filters.",
)


# Check whether a Customer ID column is available.
if not analytics_info.get("customer_column"):
    st.warning("Customer-level analysis is unavailable because no Customer ID column is mapped.", icon="⚠️")
    render_empty_state(
        "No Customer ID available",
        "Map a Customer ID column on the Upload Data page to enable customer analytics.",
    )
    st.stop()


# Display the customer overview section.
st.subheader("Customer Overview")

# Create unique keys for the customer filters.
dataset_signature = st.session_state.get("shoppulse_dataset_signature", "active")
st.session_state.setdefault("customer_filter_version", 0)
filter_suffix = f"{str(dataset_signature)[-16:]}_{st.session_state['customer_filter_version']}"

# Create three columns for customer filters.
filter_columns = st.columns(3)
date_range = None


# Filter customers by order date.
with filter_columns[0]:
    if analytics_info.get("date_column") and analytics_frame["__sp_order_date"].notna().any():
        valid_dates = analytics_frame["__sp_order_date"].dropna()
        date_value = st.date_input(
            "Date range",
            value=(valid_dates.min().date(), valid_dates.max().date()),
            key=f"customer_date_{filter_suffix}",
        )
        if isinstance(date_value, (tuple, list)) and len(date_value) == 2:
            date_range = (date_value[0], date_value[1])
    else:
        st.caption("Date filter unavailable: map a valid Order Date column.")


# Filter customers by product category.
with filter_columns[1]:
    category_column = analytics_info.get("category_column")
    if category_column:
        category_values = sorted(analytics_frame[category_column].dropna().astype(str).unique().tolist())
        category = st.selectbox("Product category", ["All categories", *category_values], key=f"customer_category_{filter_suffix}")
    else:
        category = None
        st.caption("Category filter unavailable.")


# Allow users to search for a customer.
with filter_columns[2]:
    customer_search = st.text_input("Customer search", placeholder="Search Customer ID", key=f"customer_search_{filter_suffix}").strip()


# Add a button to clear all filters.
if st.button("Clear filters", type="secondary"):
    st.session_state["customer_filter_version"] += 1
    st.rerun()


# Apply selected filters to the dataset.
filtered_frame = filter_analytics_frame(analytics_frame, analytics_info, date_range, category, None, None, customer_search)

# Calculate customer performance and key metrics.
performance = customer_performance(filtered_frame, analytics_info)
kpis = customer_kpis(filtered_frame, analytics_info)


# Define key customer performance metrics.
cards = [
    ("Total Unique Customers", kpis["unique_customers"], "Unique customers in the filtered data.", "♙"),
    ("Average Spending / Customer", kpis["average_spending"], "Filtered revenue divided by customers.", "↗"),
    ("Average Orders / Customer", kpis["average_orders"], "Unique orders divided by customers.", "▣"),
    ("Repeat Customer Rate", kpis["repeat_rate"], "Customers with more than one unique order.", "★"),
]

# Create four columns for KPI cards.
kpi_columns = st.columns(4)

# Format and display customer KPI values.
for column, (label, value, note, icon) in zip(kpi_columns, cards):
    if value is None:
        display_value = "Not available"
    elif label == "Repeat Customer Rate":
        display_value = f"{value:.1f}%"
    elif label == "Average Orders / Customer":
        display_value = f"{value:,.2f}"
    else:
        display_value = f"{value:,.2f}" if label != "Total Unique Customers" else f"{int(value):,}"

    # Display each customer metric card.
    with column:
        st.markdown(
            f'<div class="sp-card"><div class="sp-card-top"><div class="sp-card-icon">{icon}</div><div class="sp-card-label">{label}</div></div>'
            f'<div class="sp-card-value">{display_value}</div>'
            f'<div style="color:#A5A3AE;font-size:.78rem;margin-top:.5rem">{note}</div></div>',
            unsafe_allow_html=True,
        )


# Explain how customer metrics depend on selected filters.
st.caption("Customer metrics are calculated only from the selected date, category, and customer filters. A customer shown for a selected period may have purchases outside that selection.")


# Analyze customer purchasing behaviour.
st.write("")
st.subheader("Customer Behaviour")

# Calculate how frequently customers place orders.
frequency = customer_purchase_frequency(filtered_frame, analytics_info)
frequency_column, type_column = st.columns([1.25, 1])


# Display customer purchase frequency.
with frequency_column:
    st.markdown("**Customer purchase frequency**")
    distribution = frequency["distribution"]

    if distribution.empty:
        st.info("Purchase frequency requires both Customer ID and Order ID.", icon="💡")
    else:
        # Create a bar chart showing orders per customer.
        figure = px.bar(
            distribution,
            x="Orders per customer",
            y="Customers",
            text_auto=True,
            template="plotly_white",
            color_discrete_sequence=CHART_PALETTE,
            hover_data={"Orders per customer": True, "Customers": ":,.0f"},
        )
        figure.update_layout(xaxis_title="Unique orders per customer", yaxis_title="Customers")
        style_plotly_figure(figure, height=360)
        st.plotly_chart(figure, use_container_width=True)


# Compare one-time and repeat customers.
with type_column:
    st.markdown("**Customer type analysis**")
    one_time = frequency["one_time"]
    repeat = frequency["repeat"]

    if one_time is None or repeat is None:
        st.info("Customer type analysis requires Customer ID and Order ID.", icon="💡")
    else:
        # Prepare customer type data for the pie chart.
        type_data = {"Customer Type": ["One-time customers", "Repeat customers"], "Customers": [one_time, repeat]}

        # Create a pie chart showing customer types.
        figure = px.pie(
            type_data,
            names="Customer Type",
            values="Customers",
            hole=0.58,
            template="plotly_white",
            color_discrete_sequence=["#4F46E5", "#EC0A8F", "#14B8A6", "#F4B740"],
        )
        figure.update_traces(textposition="inside", textinfo="percent+label", hovertemplate="%{label}<br>Customers: %{value:,}<extra></extra>")
        style_plotly_figure(figure, height=360)
        st.plotly_chart(figure, use_container_width=True)


# Display the highest-performing customers.
st.subheader("Top Customers")

if performance.empty:
    st.info("No customer records match the current filters.", icon="💡")
else:
    # Check which customer ranking metrics are available.
    ranking_options = []
    if "Total Spending" in performance.columns:
        ranking_options.append("Total Revenue")
    if "Unique Orders" in performance.columns:
        ranking_options.append("Number of Orders")
    if "Average Order Value" in performance.columns:
        ranking_options.append("Average Order Value")

    if not ranking_options:
        st.info("No customer ranking metric is available for this dataset.", icon="💡")
    else:
        # Allow users to select a customer ranking metric.
        ranking = st.selectbox("Rank customers by", ranking_options, key=f"customer_ranking_{filter_suffix}")

        # Match the selected metric with its data column.
        ranking_column = {"Total Revenue": "Total Spending", "Number of Orders": "Unique Orders", "Average Order Value": "Average Order Value"}[ranking]

        # Select the top 10 customers based on the chosen metric.
        top_customers = performance.dropna(subset=[ranking_column]).sort_values(ranking_column, ascending=False).head(10)

        # Create a chart showing top customers.
        figure = px.bar(
            top_customers.sort_values(ranking_column),
            x=ranking_column,
            y="Customer ID",
            orientation="h",
            text_auto=".2f",
            template="plotly_white",
            color_discrete_sequence=CHART_PALETTE,
            hover_data={ranking_column: ":,.2f"},
        )
        figure.update_layout(xaxis_title=ranking, yaxis_title=None)
        style_plotly_figure(figure, height=420)
        st.plotly_chart(figure, use_container_width=True)


# Display how customer spending is distributed.
st.subheader("Customer Spending Distribution")

if "Total Spending" not in performance.columns:
    st.info("Spending distribution is unavailable because no usable revenue field is mapped.", icon="💡")
else:
    # Get available customer spending values.
    spending = performance.dropna(subset=["Total Spending"])

    if spending.empty:
        st.info("No customer spending values are available after filtering.", icon="💡")
    else:
        # Create a histogram to show spending distribution.
        figure = px.histogram(
            spending,
            x="Total Spending",
            nbins=min(12, max(4, len(spending))),
            template="plotly_white",
            color_discrete_sequence=["#F4B740", "#EC0A8F", "#4F46E5", "#14B8A6"],
            hover_data={"Total Spending": ":,.2f"},
        )
        figure.update_layout(xaxis_title="Total spending", yaxis_title="Customers")
        style_plotly_figure(figure, height=360)
        st.plotly_chart(figure, use_container_width=True)


# Analyze customers using RFM (Recency, Frequency, Monetary).
st.subheader("RFM Analysis")

if "RFM Category" not in performance.columns:

    # Identify the fields required for RFM analysis.
    missing_rfm = [
        label
        for label, available in (
            ("Customer ID", analytics_info.get("customer_column")),
            ("Order ID", analytics_info.get("order_column")),
            ("Order Date", analytics_info.get("date_column") and filtered_frame["__sp_order_date"].notna().any()),
            ("revenue", analytics_info.get("revenue_available")),
        )
        if not available
    ]

    st.info("RFM analysis is unavailable. Missing or unusable fields: " + ", ".join(missing_rfm) + ".", icon="💡")

else:
    # Count customers in each RFM category.
    rfm_counts = performance["RFM Category"].value_counts().rename_axis("RFM Category").reset_index(name="Customers")

    # Create a chart showing customer RFM categories.
    figure = px.bar(rfm_counts, x="RFM Category", y="Customers", text_auto=True, template="plotly_white", color="RFM Category", color_discrete_sequence=CHART_PALETTE)
    figure.update_layout(xaxis_title=None, yaxis_title="Customers")
    style_plotly_figure(figure, height=340)
    st.plotly_chart(figure, use_container_width=True)

    # Explain how RFM scores and customer categories are calculated.
    with st.expander("How RFM scoring works"):
        st.markdown(
            "RFM uses four quantile-based scores when enough distinct values exist: **Recency** scores newer purchases higher, while **Frequency** and **Monetary** score larger values higher. "
            "Each component is scored from 1 to 4; tied or very small datasets are handled safely. Categories are rule-based: high monetary + frequency scores produce High-Value Customers; high frequency produces Loyal Customers; recent multi-order customers are Potential Loyal Customers; older multi-order customers are At-Risk Customers; remaining customers are Low-Activity Customers."
        )


# Display detailed customer performance in a table.
st.subheader("Customer Performance Table")

if performance.empty:
    st.info("No customer records match the current filters.", icon="💡")
else:
    # Select the customer details available for display.
    visible_columns = [
        column
        for column in ["Customer ID", "Unique Orders", "Total Spending", "Average Order Value", "Last Purchase Date", "RFM Category"]
        if column in performance.columns
    ]

    # Create a copy containing only the selected columns.
    table = performance[visible_columns].copy()

    # Allow users to select a sorting option.
    sort_options = [column for column in visible_columns if column != "Customer ID"]
    sort_by = st.selectbox("Sort customer table by", sort_options, key=f"customer_table_sort_{filter_suffix}") if sort_options else "Customer ID"

    # Sort the customer table.
    table = table.sort_values(sort_by, ascending=sort_by == "Last Purchase Date", na_position="last")

    # Format numerical values and display the table.
    formatters = {column: "{:,.2f}" for column in ["Total Spending", "Average Order Value"] if column in table.columns}
    st.dataframe(table.style.format(formatters, na_rep="Not available"), use_container_width=True, hide_index=True, height=420)
