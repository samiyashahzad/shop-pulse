import streamlit as st

from utils.analytics import build_analytics_frame, filter_analytics_frame
from utils.column_mapping import detect_column_mapping
from utils.data_loader import MAPPING_KEY, get_uploaded_dataset, initialize_session_state
from utils.insights import generate_business_insights
from utils.reports import build_csv, build_excel, build_pdf, build_report_tables
from utils.styles import apply_styles, render_empty_state, render_page_header, render_sidebar


st.set_page_config(page_title="ShopPulse | Reports", page_icon="📄", layout="wide", initial_sidebar_state="expanded")
apply_styles()
initialize_session_state()
render_sidebar()

dataframe = get_uploaded_dataset()
render_page_header("Workspace · Exports", "Reports", "Export the active ShopPulse analysis as a professional PDF, formatted Excel workbook, or focused CSV tables.")
if dataframe is None:
    render_empty_state("Upload a dataset to create reports", "Open Upload Data from the sidebar. Reports are generated locally from the active uploaded dataset.")
    st.stop()

mapping = st.session_state[MAPPING_KEY] or detect_column_mapping(dataframe)
st.session_state[MAPPING_KEY] = mapping
frame, info = build_analytics_frame(dataframe, mapping)
signature = str(st.session_state.get("shoppulse_dataset_signature", "active"))[-16:]

st.subheader("Report filters")
filter_columns = st.columns(5)
date_range = None
with filter_columns[0]:
    if info.get("date_column") and frame["__sp_order_date"].notna().any():
        dates = frame["__sp_order_date"].dropna()
        selected = st.date_input("Date range", (dates.min().date(), dates.max().date()), key=f"report_dates_{signature}")
        if isinstance(selected, (tuple, list)) and len(selected) == 2:
            date_range = (selected[0], selected[1])
    else:
        st.caption("Date filter unavailable")
with filter_columns[1]:
    category_column = info.get("category_column")
    categories = sorted(frame[category_column].dropna().astype(str).unique()) if category_column else []
    category = st.selectbox("Category", ["All categories", *categories], key=f"report_category_{signature}") if category_column else None
with filter_columns[2]:
    product_column = info.get("product_column")
    product = st.text_input("Product", placeholder="Search product name or ID", key=f"report_product_{signature}").strip() if product_column else None
with filter_columns[3]:
    customer_column = info.get("customer_column")
    customer = st.text_input("Customer", placeholder="Search customer ID", key=f"report_customer_{signature}").strip() if customer_column else None
with filter_columns[4]:
    payment_column = info.get("payment_column")
    payments = sorted(frame[payment_column].dropna().astype(str).unique()) if payment_column else []
    payment = st.selectbox("Payment method", ["All payment methods", *payments], key=f"report_payment_{signature}") if payment_column else None

filtered = filter_analytics_frame(frame, info, date_range, category, payment, product or None, customer or None)
filter_description = "Active filters: " + "; ".join([
    f"date={date_range[0]} to {date_range[1]}" if date_range else "date=all",
    f"category={category}" if category else "category=all",
    f"product={product}" if product else "product=all",
    f"customer={customer}" if customer else "customer=all",
    f"payment={payment}" if payment else "payment=all",
])
insights = generate_business_insights(filtered, info)
summary, tables = build_report_tables(filtered, info, insights)

st.caption(f"Reports use {len(filtered):,} filtered transaction rows. {filter_description}")
if filtered.empty:
    st.warning("The current filters return no rows. Adjust the filters before exporting.", icon="⚠️")
else:
    st.subheader("Business report")
    st.write("Download a formatted PDF containing the executive summary, sales, product, customer, RFM, and calculated business insights sections that are available for this dataset.")
    try:
        pdf_bytes = build_pdf(summary, tables, insights, filter_description)
        st.download_button("Download PDF business report", data=pdf_bytes, file_name="shoppulse_business_report.pdf", mime="application/pdf", type="primary", key=f"pdf_{signature}")
    except Exception as error:
        st.error(f"The PDF could not be generated: {error}")

    st.subheader("Excel workbook")
    st.write("Download separate, formatted sheets for the executive summary and every available analytical table.")
    try:
        excel_bytes = build_excel(summary, tables, filter_description)
        st.download_button("Download Excel workbook", data=excel_bytes, file_name="shoppulse_analytics_report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"excel_{signature}")
    except Exception as error:
        st.error(f"The Excel workbook could not be generated: {error}")

    st.subheader("CSV exports")
    csv_options = [("Sales summary", "Sales Summary"), ("Product performance", "Product Performance"), ("Customer performance", "Customer Performance"), ("Business insights", "Business Insights")]
    csv_columns = st.columns(4)
    for column, (label, table_name) in zip(csv_columns, csv_options):
        with column:
            if table_name in tables:
                st.download_button(f"Download {label}", data=build_csv(tables[table_name]), file_name=f"shoppulse_{table_name.lower().replace(' ', '_')}.csv", mime="text/csv", key=f"csv_{table_name}_{signature}")
            else:
                st.caption(f"{label.title()} unavailable for the current dataset.")

    st.subheader("Included report sections")
    st.write(", ".join(["Executive Summary", *tables.keys()]))
