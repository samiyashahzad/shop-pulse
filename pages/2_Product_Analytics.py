import plotly.express as px
import streamlit as st

from utils.analytics import (
    build_analytics_frame,
    filter_analytics_frame,
    product_kpis,
    product_performance,
)
from utils.column_mapping import detect_column_mapping
from utils.data_loader import MAPPING_KEY, get_uploaded_dataset, initialize_session_state
from utils.styles import CHART_PALETTE, apply_styles, render_empty_state, render_page_header, render_sidebar, style_plotly_figure


st.set_page_config(page_title="ShopPulse | Product Analytics", page_icon="📦", layout="wide", initial_sidebar_state="expanded")

apply_styles()
initialize_session_state()
render_sidebar()

dataframe = get_uploaded_dataset()
if dataframe is None:
    render_page_header(
        "Analytics · Catalog",
        "Product Analytics",
        "Explore product performance, assortment and sales contribution.",
    )
    render_empty_state(
        "Upload a dataset to activate product analytics",
        "Open Upload Data from the sidebar to load a dataset with Product Name or Product ID, Quantity, and revenue information.",
    )
    st.stop()

mapping = st.session_state[MAPPING_KEY]
if not mapping:
    mapping = detect_column_mapping(dataframe)
    st.session_state[MAPPING_KEY] = mapping

analytics_frame, analytics_info = build_analytics_frame(dataframe, mapping)
render_page_header(
    "Analytics · Catalog",
    "Product Analytics",
    "Compare product revenue, quantity, category performance, and filtered product detail from the active dataset.",
)

product_column = analytics_info.get("product_column")
if not product_column:
    st.warning(
        "Product analytics requires a mapped Product Name or Product ID column. Other pages and dataset validation remain available.",
        icon="⚠️",
    )
    render_empty_state(
        "No product identifier available",
        "Map Product Name or Product ID on the Upload Data page to enable product-level analysis.",
    )
    st.stop()

dataset_signature = st.session_state.get("shoppulse_dataset_signature", "active")
filter_suffix = str(dataset_signature)[-16:]
filter_columns = st.columns(3)
date_range = None

with filter_columns[0]:
    if analytics_info.get("date_column") and analytics_frame["__sp_order_date"].notna().any():
        valid_dates = analytics_frame["__sp_order_date"].dropna()
        date_value = st.date_input(
            "Order date range",
            value=(valid_dates.min().date(), valid_dates.max().date()),
            key=f"product_date_{filter_suffix}",
        )
        if isinstance(date_value, (tuple, list)) and len(date_value) == 2:
            date_range = (date_value[0], date_value[1])
    else:
        st.caption("Date filter unavailable: map a valid Order Date column.")

with filter_columns[1]:
    category_column = analytics_info.get("category_column")
    if category_column:
        category_values = sorted(analytics_frame[category_column].dropna().astype(str).unique().tolist())
        category = st.selectbox(
            "Product category",
            ["All categories", *category_values],
            key=f"product_category_{filter_suffix}",
        )
    else:
        category = None
        st.caption("Category filter unavailable: map a Category column.")

with filter_columns[2]:
    search = st.text_input(
        "Search products",
        placeholder="Search by product name or ID",
        key=f"product_search_{filter_suffix}",
    ).strip()

filtered_frame = filter_analytics_frame(analytics_frame, analytics_info, date_range, category, None)
if search:
    filtered_frame = filtered_frame[
        filtered_frame[product_column].astype(str).str.contains(search, case=False, na=False)
    ]

performance = product_performance(filtered_frame, analytics_info)
kpis = product_kpis(filtered_frame, analytics_info)


def _kpi_value(value: object, decimals: bool = False) -> str:
    if value is None:
        return "Not available"
    if isinstance(value, dict):
        amount = value.get("value")
        product = value.get("product", "")
        formatted = f"{amount:,.2f}" if decimals else f"{amount:,.0f}"
        return f"{product} · {formatted}"
    if decimals:
        return f"{float(value):,.2f}"
    return f"{int(value):,}"


kpi_columns = st.columns(4)
kpi_cards = [
    ("Total unique products", _kpi_value(kpis["unique_products"]), "Products represented in the filtered data.", "▦", ""),
    ("Best-selling product", _kpi_value(kpis["best_selling_product"]), "Highest total quantity sold.", "★", "sp-card-icon--success"),
    ("Highest-revenue product", _kpi_value(kpis["highest_revenue_product"], decimals=True), "Highest total revenue.", "↗", "sp-card-icon--warning"),
    ("Average revenue per product", _kpi_value(kpis["average_revenue_per_product"], decimals=True), "Mean product revenue in the filtered data.", "◌", ""),
]
for column, (label, value, note, icon, icon_class) in zip(kpi_columns, kpi_cards):
    with column:
        st.markdown(
            f'<div class="sp-card"><div class="sp-card-top"><div class="sp-card-icon {icon_class}">{icon}</div><div class="sp-card-label">{label}</div></div>'
            f'<div class="sp-card-value">{value}</div>'
            f'<div style="color:#A5A3AE;font-size:.78rem;margin-top:.5rem">{note}</div></div>',
            unsafe_allow_html=True,
        )

st.write("")
revenue_chart_column, quantity_chart_column = st.columns(2)

with revenue_chart_column:
    st.subheader("Top 10 products by revenue")
    if "Total Revenue" not in performance.columns:
        st.info("Revenue data is unavailable for this dataset.", icon="💡")
    else:
        revenue_data = performance.dropna(subset=["Total Revenue"]).sort_values("Total Revenue", ascending=False).head(10)
        if revenue_data.empty:
            st.info("No revenue values are available after filtering.", icon="💡")
        else:
            figure = px.bar(
                revenue_data.sort_values("Total Revenue"),
                x="Total Revenue",
                y="Product",
                orientation="h",
                text_auto=".2f",
                template="plotly_white",
                color_discrete_sequence=CHART_PALETTE,
                hover_data={"Total Revenue": ":,.2f"},
            )
            figure.update_layout(height=440, margin={"l": 10, "r": 10, "t": 20, "b": 10}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis_title="Revenue", yaxis_title=None)
            style_plotly_figure(figure, height=440)
            st.plotly_chart(figure, use_container_width=True)

with quantity_chart_column:
    st.subheader("Top 10 products by quantity")
    if "Total Quantity Sold" not in performance.columns:
        st.info("Quantity data is unavailable for this dataset.", icon="💡")
    else:
        quantity_data = performance.dropna(subset=["Total Quantity Sold"]).sort_values("Total Quantity Sold", ascending=False).head(10)
        if quantity_data.empty:
            st.info("No quantity values are available after filtering.", icon="💡")
        else:
            figure = px.bar(
                quantity_data.sort_values("Total Quantity Sold"),
                x="Total Quantity Sold",
                y="Product",
                orientation="h",
                text_auto=".2f",
                template="plotly_white",
                color_discrete_sequence=["#14B8A6", "#4F46E5", "#A78BFA", "#EC0A8F"],
                hover_data={"Total Quantity Sold": ":,.2f"},
            )
            figure.update_layout(height=440, margin={"l": 10, "r": 10, "t": 20, "b": 10}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis_title="Quantity sold", yaxis_title=None)
            style_plotly_figure(figure, height=440)
            st.plotly_chart(figure, use_container_width=True)

st.subheader("Category performance")
if not category_column:
    st.info("Category comparison is unavailable because no Category column is mapped.", icon="💡")
else:
    available_category_metrics = [metric for metric in ("Total Revenue", "Total Quantity Sold") if metric in performance.columns]
    if not available_category_metrics:
        st.info("Category comparison requires revenue or quantity data.", icon="💡")
    else:
        category_metric = st.selectbox("Compare by", available_category_metrics, key=f"product_category_metric_{filter_suffix}")
        category_value_column = "__sp_revenue" if category_metric == "Total Revenue" else "__sp_quantity"
        category_summary = (
            filtered_frame.assign(__sp_category=filtered_frame[category_column].fillna("Uncategorized").astype(str))
            .groupby("__sp_category", as_index=False)[category_value_column]
            .sum(min_count=1)
            .rename(columns={category_value_column: category_metric})
            .sort_values(category_metric, ascending=False)
        )
        figure = px.bar(
            category_summary,
            x="__sp_category",
            y=category_metric,
            text_auto=".2f",
            template="plotly_white",
            color_discrete_sequence=CHART_PALETTE,
            hover_data={category_metric: ":,.2f"},
        )
        figure.update_layout(height=380, margin={"l": 10, "r": 10, "t": 20, "b": 10}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis_title=None, yaxis_title=category_metric)
        style_plotly_figure(figure, height=380)
        st.plotly_chart(figure, use_container_width=True)

st.subheader("Product performance table")
if performance.empty:
    st.info("No products match the current filters.", icon="💡")
else:
    sort_option = st.selectbox("Sort products by", ["Revenue", "Quantity Sold", "Product Name"], key=f"product_sort_{filter_suffix}")
    sort_column = {"Revenue": "Total Revenue", "Quantity Sold": "Total Quantity Sold", "Product Name": "Product"}[sort_option]
    if sort_column in performance.columns:
        table = performance.sort_values(sort_column, ascending=sort_option == "Product Name", na_position="last")
    else:
        table = performance
        st.caption(f"{sort_option} sorting is unavailable for this dataset.")
    formatters = {column: "{:,.2f}" for column in ("Total Quantity Sold", "Total Revenue", "Average Selling Price") if column in table.columns}
    st.dataframe(table.style.format(formatters), use_container_width=True, hide_index=True, height=420)

if "Average Selling Price" not in performance.columns:
    st.caption("Average Selling Price is unavailable because neither usable revenue and quantity nor Unit Price is mapped.")
