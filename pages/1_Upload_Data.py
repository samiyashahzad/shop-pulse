import streamlit as st
import pandas as pd

from utils.column_mapping import detect_column_mapping, mapping_options
from utils.data_cleaning import dataset_overview, validate_dataset
from utils.data_loader import (
    DATASET_FILENAME_KEY,
    DATASET_KEY,
    DATASET_SIGNATURE_KEY,
    DATASET_SIZE_KEY,
    MAPPING_KEY,
    SUPPORTED_EXTENSIONS,
    UPLOAD_WIDGET_VERSION_KEY,
    format_file_size,
    get_uploaded_dataset,
    initialize_session_state,
    read_uploaded_file,
    remove_uploaded_dataset,
    store_uploaded_dataset,
    uploaded_file_signature,
)
from utils.styles import apply_styles, render_page_header, render_sidebar


st.set_page_config(page_title="ShopPulse | Upload Data", page_icon="📤", layout="wide", initial_sidebar_state="expanded")

apply_styles()
initialize_session_state()
render_sidebar()
render_page_header(
    "Workspace · Data intake",
    "Upload Data",
    "Bring your e-commerce data into the ShopPulse workspace. ShopPulse validates your file without changing the original records.",
)

uploader_key = f"shoppulse_uploader_{st.session_state[UPLOAD_WIDGET_VERSION_KEY]}"
uploaded_file = st.file_uploader(
    "Choose a CSV or Excel dataset",
    type=[extension.lstrip(".") for extension in sorted(SUPPORTED_EXTENSIONS)],
    key=uploader_key,
    help="Supported formats: .csv, .xlsx and .xls",
)

if uploaded_file is not None:
    signature = uploaded_file_signature(uploaded_file)
    if signature != st.session_state[DATASET_SIGNATURE_KEY]:
        try:
            loaded_dataframe = read_uploaded_file(uploaded_file)
            store_uploaded_dataset(loaded_dataframe, uploaded_file)
            st.success(f"Loaded {uploaded_file.name} successfully.", icon="✅")
        except ValueError as error:
            st.error(str(error), icon="⚠️")

dataframe = get_uploaded_dataset()
if dataframe is None:
    st.info("No dataset has been uploaded yet. Use the drop area above to begin.", icon="💡")
    st.stop()

file_columns = st.columns([3, 1, 1])
with file_columns[0]:
    st.markdown(f"**Uploaded file**  \n`{st.session_state[DATASET_FILENAME_KEY]}`")
with file_columns[1]:
    st.metric("File size", format_file_size(st.session_state[DATASET_SIZE_KEY]))
with file_columns[2]:
    if st.button("Remove dataset", type="secondary", use_container_width=True):
        remove_uploaded_dataset()
        st.rerun()

st.divider()

overview_data = dataset_overview(dataframe)
overview = {
    "rows": overview_data["rows"],
    "columns": overview_data["columns"],
    "missing": overview_data["missing_values"],
    "duplicates": overview_data["duplicate_rows"],
}
metric_columns = st.columns(4)
for column, label, value in zip(
    metric_columns,
    ["Total rows", "Total columns", "Missing values", "Duplicate rows"],
    [overview["rows"], overview["columns"], overview["missing"], overview["duplicates"]],
):
    column.metric(label, f"{value:,}")

tab_overview, tab_preview, tab_mapping, tab_validation = st.tabs(
    ["Dataset overview", "Data preview", "Column mapping", "Validation"]
)

with tab_overview:
    st.subheader("Column data types")
    st.dataframe(overview_data["dtypes"], use_container_width=True, hide_index=True, height=360)

with tab_preview:
    st.subheader("First 20 records")
    st.dataframe(dataframe.head(20), use_container_width=True, height=440)
    with st.expander("Inspect column names"):
        st.write(list(dataframe.columns))

    st.subheader("Basic dataset summary")
    summary = pd.DataFrame(
        {
            "Column": [str(column) for column in dataframe.columns],
            "Data type": [str(dtype) for dtype in dataframe.dtypes],
            "Non-null": [int(dataframe[column].notna().sum()) for column in dataframe.columns],
            "Unique values": [int(dataframe[column].nunique(dropna=True)) for column in dataframe.columns],
        }
    )
    st.dataframe(summary, use_container_width=True, hide_index=True, height=360)

with tab_mapping:
    st.subheader("Detected column mapping")
    if not st.session_state[MAPPING_KEY]:
        st.session_state[MAPPING_KEY] = detect_column_mapping(dataframe)

    options = mapping_options(dataframe)
    selected_mapping: dict[str, str | None] = {}
    mapping_columns = st.columns(2)
    for index, (field, detected_column) in enumerate(st.session_state[MAPPING_KEY].items()):
        widget_key = f"shoppulse_mapping_{field.lower().replace(' ', '_')}"
        current_value = detected_column if detected_column in options else "— Not mapped —"
        default_index = options.index(current_value)
        with mapping_columns[index % 2]:
            selected = st.selectbox(field, options, index=default_index, key=widget_key)
        selected_mapping[field] = None if selected == "— Not mapped —" else selected

    if st.button("Save column mapping", type="primary"):
        st.session_state[MAPPING_KEY] = selected_mapping
        st.success("Column mapping saved for this session.", icon="✅")

    st.caption("Automatic detection uses common variations such as customer_id, Customer_ID and cust_id. Fields not present in a dataset can remain unmapped.")

with tab_validation:
    st.subheader("Data validation")
    validation = validate_dataset(dataframe, st.session_state[MAPPING_KEY] or detect_column_mapping(dataframe))

    validation_metrics = st.columns(3)
    validation_metrics[0].metric("Missing values", f"{validation['missing_value_total']:,}")
    validation_metrics[1].metric("Duplicate rows", f"{validation['duplicate_rows']:,}")
    validation_metrics[2].metric("Missing essential fields", f"{len(validation['missing_essential']):,}")

    if validation["missing_essential"]:
        st.warning("Essential fields not detected: " + ", ".join(validation["missing_essential"]), icon="⚠️")
    elif validation["empty_essential"]:
        st.warning("Essential fields are present but entirely empty: " + ", ".join(validation["empty_essential"]), icon="⚠️")
    else:
        st.success("All configured essential fields are present.", icon="✅")

    if validation["missing_value_total"]:
        st.markdown("**Missing values by column**")
        st.dataframe(validation["missing_values"], use_container_width=True, hide_index=True)
    else:
        st.success("No missing values detected.", icon="✅")

    invalid_dates = validation["invalid_dates"]
    if not invalid_dates.empty and int(invalid_dates["Invalid values"].sum()) > 0:
        st.warning("Invalid dates were found in the detected order-date column.", icon="⚠️")
        st.dataframe(invalid_dates, use_container_width=True, hide_index=True)
    else:
        st.success("No invalid dates detected in the mapped order-date column.", icon="✅")

    invalid_numerics = validation["invalid_numerics"]
    if not invalid_numerics.empty and int(invalid_numerics["Invalid values"].sum()) > 0:
        st.warning("Non-numeric values were found in mapped numerical fields.", icon="⚠️")
        st.dataframe(invalid_numerics, use_container_width=True, hide_index=True)
    else:
        st.success("No incorrect numerical values detected in mapped numerical fields.", icon="✅")

    st.caption("Validation is report-only. ShopPulse does not silently delete, coerce or overwrite records.")
