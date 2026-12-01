"""ShopPulse compact bento-grid business overview dashboard."""

import plotly.express as px
import streamlit as st

from utils.analytics import (
    average_order_value,
    build_analytics_frame,
    calculate_kpis,
    category_revenue,
    category_summary,
    customer_purchase_frequency,
    filter_analytics_frame,
    order_distribution,
    sales_trend,
    top_products,
)
from utils.column_mapping import detect_column_mapping
from utils.data_loader import MAPPING_KEY, get_uploaded_dataset, initialize_session_state
from utils.styles import apply_styles, render_empty_state, render_sidebar, style_plotly_figure


BI_PALETTE = ["#4F46E5", "#7C3AED", "#0EA5E9", "#10B981", "#F59E0B", "#EC0A8F", "#CBD5E1"]


# Set page-wide Streamlit options before rendering any dashboard elements.
st.set_page_config(page_title="ShopPulse | Analytics", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

# Apply the shared design and initialize session state before loading user data.
apply_styles()
initialize_session_state()
render_sidebar()

# Read the dataset stored for this Streamlit session.
dataframe = get_uploaded_dataset()
if dataframe is None:
    st.markdown('<div class="sp-kicker">Overview · Local workspace</div><div class="sp-page-title">ShopPulse Analytics</div>', unsafe_allow_html=True)
    render_empty_state("Upload a dataset to activate the dashboard", "Open Upload Data from the sidebar to load a CSV or Excel file. All dashboard values will then be calculated from that dataset.")
    st.stop()

# Reuse the saved column mapping, or infer one when this dataset has none.
mapping = st.session_state[MAPPING_KEY]
if not mapping:
    mapping = detect_column_mapping(dataframe)
    st.session_state[MAPPING_KEY] = mapping

# Add normalized analysis columns without changing the uploaded DataFrame.
analytics_frame, analytics_info = build_analytics_frame(dataframe, mapping)
dataset_signature = st.session_state.get("shoppulse_dataset_signature", "active")
st.session_state.setdefault("dashboard_filter_version", 0)
filter_suffix = f"{str(dataset_signature)[-16:]}_{st.session_state['dashboard_filter_version']}"

# Row 1: collect the available dashboard filters in one place.
header_column, slicer_column = st.columns([.9, 4.1], gap="small")
with header_column:
    st.markdown('<div class="sp-kicker">Business intelligence</div><div class="sp-page-title" style="font-size:2rem;margin-top:.25rem">ShopPulse Analytics</div><div style="color:#64748B;font-size:.82rem;margin-top:.3rem">Live overview of your uploaded commerce data.</div>', unsafe_allow_html=True)

with slicer_column:
    with st.container(border=True):
        slicers = st.columns([2, 1.2, 1.05, 1.05, 1.8, .35], gap="small")
        date_range = None
        with slicers[0]:
            if analytics_info.get("date_column") and analytics_frame["__sp_order_date"].notna().any():
                valid_dates = analytics_frame["__sp_order_date"].dropna()
                date_value = st.date_input("Date range", value=(valid_dates.min().date(), valid_dates.max().date()), key=f"dashboard_date_{filter_suffix}")
                if isinstance(date_value, (tuple, list)) and len(date_value) == 2:
                    date_range = (date_value[0], date_value[1])
            else:
                st.caption("Date unavailable")
        with slicers[1]:
            category_column = analytics_info.get("category_column")
            if category_column:
                category_values = sorted(analytics_frame[category_column].dropna().astype(str).unique().tolist())
                category = st.selectbox("Category", ["All categories", *category_values], key=f"dashboard_category_{filter_suffix}")
            else:
                category = None
                st.caption("Category unavailable")
        with slicers[2]:
            if analytics_info.get("product_column"):
                product_query = st.text_input("Product", placeholder="Search", key=f"dashboard_product_{filter_suffix}").strip()
            else:
                product_query = None
                st.caption("Product unavailable")
        with slicers[3]:
            if analytics_info.get("customer_column"):
                customer_query = st.text_input("Customer", placeholder="Search", key=f"dashboard_customer_{filter_suffix}").strip()
            else:
                customer_query = None
                st.caption("Customer unavailable")
        with slicers[4]:
            payment_column = analytics_info.get("payment_column")
            if payment_column:
                payment_values = sorted(analytics_frame[payment_column].dropna().astype(str).unique().tolist())
                payment_method = st.selectbox("Payment method", ["All payment methods", *payment_values], key=f"dashboard_payment_{filter_suffix}")
            else:
                payment_method = None
                st.caption("Payment unavailable")
        with slicers[5]:
            st.markdown('<div style="height:1.65rem"></div>', unsafe_allow_html=True)
            if st.button("↺", help="Reset dashboard filters", key=f"dashboard_reset_{filter_suffix}"):
                st.session_state["dashboard_filter_version"] += 1
                st.rerun()

# Apply selected filters before calculating metrics or rendering charts.
filtered_frame = filter_analytics_frame(analytics_frame, analytics_info, date_range, category, payment_method, product_query, customer_query)
base_kpis = calculate_kpis(filtered_frame, analytics_info)
aov = average_order_value(filtered_frame, analytics_info)

# Row 2: show filtered headline metrics beside the revenue trend.
kpi_column, trend_column = st.columns([1.15, 1.35], gap="small")
primary_kpis = [
    ("Total Revenue", base_kpis["Total Revenue"], "↗", ""),
    ("Total Orders", base_kpis["Total Orders"], "▤", "sp-card-icon--success"),
    ("Total Customers", base_kpis["Total Customers"], "♙", ""),
    ("Average Order Value", aov, "◇", "sp-card-icon--warning"),
    ("Products Sold", base_kpis["Total Products Sold"], "▦", ""),
]

with kpi_column:
    with st.container(border=True):
        st.markdown('<div class="sp-bi-title">Business overview</div><div class="sp-bi-subtitle">Current filtered totals</div>', unsafe_allow_html=True)
        for row_start, row_end in ((0, 3), (3, 5)):
            kpi_row = st.columns(3 if row_end - row_start == 3 else 2, gap="small")
            for column, (label, value, icon, icon_class) in zip(kpi_row, primary_kpis[row_start:row_end]):
                if value is None:
                    display_value = "N/A"
                elif label in {"Total Revenue", "Average Order Value"}:
                    display_value = f"{value:,.2f}"
                elif float(value).is_integer():
                    display_value = f"{int(value):,}"
                else:
                    display_value = f"{value:,.2f}"
                with column:
                    st.markdown(f'<div class="sp-kpi-card"><div class="sp-card-icon {icon_class}">{icon}</div><div class="sp-card-value">{display_value}</div><div class="sp-card-label">{label}</div></div>', unsafe_allow_html=True)
            if row_end == 3:
                st.write("")

with trend_column:
    with st.container(border=True):
        trend_header, trend_selector = st.columns([1.6, .8], gap="small")
        with trend_header:
            st.markdown('<div class="sp-bi-title">Revenue over time</div><div class="sp-bi-subtitle">Selected reporting period</div>', unsafe_allow_html=True)
        with trend_selector:
            aggregation = st.selectbox("Aggregate by", ["Day", "Week", "Month"], key=f"dashboard_aggregation_{filter_suffix}", label_visibility="collapsed")
        trend = sales_trend(filtered_frame, analytics_info, aggregation)
        if trend.empty:
            st.info("Revenue over time is unavailable. A valid Order Date and revenue calculation are required.", icon="💡")
        else:
            figure = px.area(trend, x="Date", y="Revenue", markers=True, template="plotly_white")
            figure.update_traces(line={"color": "#4F46E5", "width": 3}, marker={"color": "#EC0A8F", "size": 6}, fillcolor="rgba(79,70,229,.14)")
            figure.update_layout(hovermode="x unified", yaxis_title=None, xaxis_title=None, showlegend=False)
            style_plotly_figure(figure, height=245)
            st.plotly_chart(figure, use_container_width=True)

# Row 3: prepare category, product, and order summaries for their charts.
category_tile, product_tile, order_tile = st.columns(3, gap="small")
category_data = category_revenue(filtered_frame, analytics_info)
products = top_products(filtered_frame, analytics_info)
distribution_info = order_distribution(filtered_frame, analytics_info)
order_data = distribution_info["data"]

with category_tile:
    with st.container(border=True):
        st.markdown('<div class="sp-bi-title">Top categories</div><div class="sp-bi-subtitle">Revenue mix</div>', unsafe_allow_html=True)
        if category_data.empty:
            st.info("Category revenue is unavailable. Map Category and a revenue source to enable it.", icon="💡")
        else:
            figure = px.pie(category_data, names="Category", values="Revenue", hole=.6, template="plotly_white", color_discrete_sequence=BI_PALETTE, hover_data={"Revenue": ":,.2f"})
            figure.update_traces(textposition="outside", textinfo="label+percent", pull=[.02] * len(category_data), hovertemplate="%{label}<br>Revenue: %{value:,.2f}<extra></extra>")
            figure.update_layout(showlegend=False)
            style_plotly_figure(figure, height=245)
            st.plotly_chart(figure, use_container_width=True)
with product_tile:
    with st.container(border=True):
        st.markdown('<div class="sp-bi-title">Top products</div><div class="sp-bi-subtitle">Revenue leaders</div>', unsafe_allow_html=True)
        if products.empty:
            st.info("Top products are unavailable. Product, Quantity, and revenue fields are required.", icon="💡")
        else:
            product_chart_data = products.sort_values("Revenue", ascending=True)
            figure = px.bar(product_chart_data, x="Revenue", y="Product", orientation="h", text_auto=".0f", template="plotly_white", color="Product", color_discrete_sequence=BI_PALETTE, hover_data={"Revenue": ":,.2f", "Quantity sold": ":,.2f"})
            figure.update_traces(textposition="outside")
            figure.update_layout(xaxis_title=None, yaxis_title=None, showlegend=False, xaxis={"showgrid": False, "zeroline": False})
            style_plotly_figure(figure, height=245)
            st.plotly_chart(figure, use_container_width=True)
with order_tile:
    with st.container(border=True):
        dimension = distribution_info["dimension"]
        st.markdown(f'<div class="sp-bi-title">Order distribution</div><div class="sp-bi-subtitle">By {dimension or "available dimension"}</div>', unsafe_allow_html=True)
        if order_data.empty:
            st.info("Order distribution is unavailable. Order ID and a usable Payment Method or Category field are required.", icon="💡")
        else:
            figure = px.pie(order_data, names="Dimension", values="Orders", hole=.6, template="plotly_white", color_discrete_sequence=BI_PALETTE)
            figure.update_traces(textposition="outside", textinfo="label+percent", hovertemplate="%{label}<br>Orders: %{value:,}<extra></extra>")
            figure.update_layout(showlegend=False)
            style_plotly_figure(figure, height=245)
            st.plotly_chart(figure, use_container_width=True)

# Row 4: compare repeat-customer behavior with category-level sales results.
frequency = customer_purchase_frequency(filtered_frame, analytics_info)
customer_tile, summary_tile = st.columns([1, 1.5], gap="small")
with customer_tile:
    with st.container(border=True):
        st.markdown('<div class="sp-bi-title">Customer frequency</div><div class="sp-bi-subtitle">Unique orders per customer</div>', unsafe_allow_html=True)
        summary_metrics = st.columns(3, gap="small")
        summary_metrics[0].metric("One-time", "N/A" if frequency["one_time"] is None else f"{frequency['one_time']:,}")
        summary_metrics[1].metric("Repeat", "N/A" if frequency["repeat"] is None else f"{frequency['repeat']:,}")
        summary_metrics[2].metric("Repeat %", "N/A" if frequency["repeat_percentage"] is None else f"{frequency['repeat_percentage']:.1f}%")
        distribution = frequency["distribution"]
        if distribution.empty:
            st.info("Customer frequency is unavailable. Customer ID and Order ID are required.", icon="💡")
        else:
            frequency_chart_data = distribution.copy()
            frequency_chart_data["Frequency"] = frequency_chart_data["Orders per customer"].astype(str)
            figure = px.bar(frequency_chart_data, x="Orders per customer", y="Customers", text_auto=True, template="plotly_white", color="Frequency", color_discrete_sequence=BI_PALETTE, hover_data={"Orders per customer": True, "Customers": ":,.0f"})
            figure.update_traces(textposition="outside")
            figure.update_layout(xaxis_title="Orders", yaxis_title=None, showlegend=False, xaxis={"dtick": 1})
            style_plotly_figure(figure, height=190)
            st.plotly_chart(figure, use_container_width=True)
with summary_tile:
    with st.container(border=True):
        summary_header, summary_selector = st.columns([1.8, 1], gap="small")
        with summary_header:
            st.markdown('<div class="sp-bi-title" style="text-align:left">Sales summary</div><div class="sp-bi-subtitle" style="text-align:left">Category-level performance</div>', unsafe_allow_html=True)
        summary_table = category_summary(filtered_frame, analytics_info)
        if summary_table.empty:
            st.info("Category summary is unavailable because no Category column is mapped.", icon="💡")
        else:
            available_sort_columns = [column for column in ["Category", "Unique Orders", "Quantity Sold", "Revenue", "Average Order Value"] if column in summary_table.columns]
            with summary_selector:
                sort_summary_by = st.selectbox("Sort summary by", available_sort_columns, key=f"dashboard_summary_sort_{filter_suffix}", label_visibility="collapsed")
            summary_table = summary_table.sort_values(sort_summary_by, ascending=sort_summary_by == "Category", na_position="last")
            formatters = {column: "{:,.2f}" for column in ["Quantity Sold", "Revenue", "Average Order Value"] if column in summary_table.columns}
            st.dataframe(summary_table.style.format(formatters), use_container_width=True, hide_index=True, height=230)

# Keep the full product breakdown and calculation note available on demand.
with st.expander("Detailed product table and calculation note"):
    if products.empty:
        st.info("Product detail is unavailable.", icon="💡")
    else:
        st.dataframe(products.style.format({"Quantity sold": "{:,.2f}", "Revenue": "{:,.2f}"}), use_container_width=True, hide_index=True, height=260)
    st.caption(str(analytics_info["revenue_note"]))
