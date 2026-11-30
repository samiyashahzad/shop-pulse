import pandas as pd
import streamlit as st

from utils.analytics import build_analytics_frame, filter_analytics_frame
from utils.column_mapping import detect_column_mapping
from utils.data_loader import MAPPING_KEY, get_uploaded_dataset, initialize_session_state
from utils.insights import generate_business_insights
from utils.styles import apply_styles, render_empty_state, render_page_header, render_sidebar


st.set_page_config(page_title="ShopPulse | Business Insights", page_icon="💡", layout="wide", initial_sidebar_state="expanded")
apply_styles()
initialize_session_state()
render_sidebar()

dataframe = get_uploaded_dataset()
render_page_header("Overview · Rule-based intelligence", "Business Insights", "Translate the active dataset into transparent, calculated observations for sales, products, customers, categories, discounts, and payments.")
if dataframe is None:
    render_empty_state("Upload a dataset to activate business insights", "Open Upload Data from the sidebar to load a CSV or Excel file. Insights are generated only from the uploaded data.")
    st.stop()

mapping = st.session_state[MAPPING_KEY] or detect_column_mapping(dataframe)
st.session_state[MAPPING_KEY] = mapping
frame, info = build_analytics_frame(dataframe, mapping)
signature = str(st.session_state.get("shoppulse_dataset_signature", "active"))[-16:]

st.subheader("Insight filters")
filter_columns = st.columns(5)
date_range = None
with filter_columns[0]:
    if info.get("date_column") and frame["__sp_order_date"].notna().any():
        dates = frame["__sp_order_date"].dropna()
        selected_dates = st.date_input("Date range", (dates.min().date(), dates.max().date()), key=f"insight_dates_{signature}")
        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
            date_range = (selected_dates[0], selected_dates[1])
    else:
        st.caption("Date filter unavailable")
with filter_columns[1]:
    category_column = info.get("category_column")
    category_values = sorted(frame[category_column].dropna().astype(str).unique()) if category_column else []
    category = st.selectbox("Category", ["All categories", *category_values], key=f"insight_category_{signature}") if category_column else None
with filter_columns[2]:
    product_column = info.get("product_column")
    product = st.text_input("Product", placeholder="Search product name or ID", key=f"insight_product_{signature}").strip() if product_column else None
with filter_columns[3]:
    customer_column = info.get("customer_column")
    customer = st.text_input("Customer", placeholder="Search customer ID", key=f"insight_customer_{signature}").strip() if customer_column else None
with filter_columns[4]:
    payment_column = info.get("payment_column")
    payment_values = sorted(frame[payment_column].dropna().astype(str).unique()) if payment_column else []
    payment = st.selectbox("Payment method", ["All payment methods", *payment_values], key=f"insight_payment_{signature}") if payment_column else None

filtered = filter_analytics_frame(frame, info, date_range, category, payment, product or None, customer or None)
insights = generate_business_insights(filtered, info)

if not insights:
    st.info("There is not enough valid data to generate a supported insight for the current filters.", icon="💡")
else:
    st.caption(f"Showing {len(insights)} calculated observations from {len(filtered):,} filtered transaction rows. These are descriptive findings, not causal predictions.")
    tone_styles = {
        "positive": ("#EAFBF1", "#28C76F", "●"),
        "caution": ("#FFF3E7", "#FF9F43", "!"),
        "neutral": ("#F0EEFF", "#7367F0", "•"),
    }
    for start in range(0, len(insights), 2):
        columns = st.columns(2)
        for column, insight in zip(columns, insights[start:start + 2]):
            background, accent, marker = tone_styles.get(insight["tone"], tone_styles["neutral"])
            with column:
                st.markdown(
                    f'<div class="sp-card" style="min-height:13rem;margin-bottom:1rem;border-top:3px solid {accent}">'
                    f'<div class="sp-card-top"><div class="sp-card-icon" style="background:{background};color:{accent}">{marker}</div>'
                    f'<div><div class="sp-kicker" style="color:{accent}">{insight["category"]}</div><div style="color:#3B4056;font-weight:700;font-size:1.05rem;margin-top:.2rem">{insight["title"]}</div></div></div>'
                    f'<div style="color:#3B4056;font-size:1rem;font-weight:700;line-height:1.45;margin-top:1rem">{insight["finding"]}</div>'
                    f'<div style="color:#A5A3AE;font-size:.86rem;line-height:1.55;margin-top:.55rem">{insight["explanation"]}</div>'
                    + (f'<div style="color:#7367F0;font-size:.82rem;line-height:1.5;margin-top:.7rem"><strong>Recommendation:</strong> {insight["recommendation"]}</div>' if insight["recommendation"] else "")
                    + (f'<div style="color:#FF9F43;font-size:.78rem;line-height:1.5;margin-top:.55rem"><strong>Limitation:</strong> {insight["limitation"]}</div>' if insight["limitation"] else "")
                    + '</div>', unsafe_allow_html=True,
                )

st.divider()
st.caption("Method note: every finding is generated from mapped columns, valid numeric/date values, unique-order rules, and the selected filters. No records are deleted or changed.")
