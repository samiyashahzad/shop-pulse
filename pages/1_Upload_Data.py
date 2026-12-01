
# Import libraries for the upload page and data handling.
import streamlit as st
import pandas as pd

# Import functions for automatic column detection.
from utils.column_mapping import detect_column_mapping, mapping_options

# Import functions for dataset overview and validation.
from utils.data_cleaning import dataset_overview, validate_dataset

# Import functions for uploading, storing, and managing datasets.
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

# Import functions for page design and sidebar.
from utils.styles import apply_styles, render_page_header, render_sidebar


# Configure the upload page.
st.set_page_config(page_title="ShopPulse | Upload Data", page_icon="📤", layout="wide", initial_sidebar_state="expanded")

# Apply styles and initialize the dashboard.
apply_styles()
initialize_session_state()
render_sidebar()

# Display the page title and introduction.
render_page_header(
    "Workspace · Data intake",
    "Upload Data",
    "Bring your e-commerce data into the ShopPulse workspace. ShopPulse validates your file without changing the original records.",
)


# Create a unique key for the file uploader.
uploader_key = f"shoppulse_uploader_{st.session_state[UPLOAD_WIDGET_VERSION_KEY]}"

# Allow users to upload CSV or Excel files.
uploaded_file = st.file_uploader(
    "Choose a CSV or Excel dataset",
    type=[extension.lstrip(".") for extension in sorted(SUPPORTED_EXTENSIONS)],
    key=uploader_key,
    help="Supported formats: .csv, .xlsx and .xls",
)


# Read and store the uploaded dataset.
if uploaded_file is not None:
    signature = uploaded_file_signature(uploaded_file)

    # Check if the uploaded file is new.
    if signature != st.session_state[DATASET_SIGNATURE_KEY]:
        try:
            loaded_dataframe = read_uploaded_file(uploaded_file)
            store_uploaded_dataset(loaded_dataframe, uploaded_file)
            st.success(f"Loaded {uploaded_file.name} successfully.", icon="✅")
        except ValueError as error:
            st.error(str(error), icon="⚠️")


# Get the currently uploaded dataset.
dataframe = get_uploaded_dataset()

# Stop the page if no dataset is available.
if dataframe is None:
    st.info("No dataset has been uploaded yet. Use the drop area above to begin.", icon="💡")
    st.stop()


# Display uploaded file information.
file_columns = st.columns([3, 1, 1])

with file_columns[0]:
    st.markdown(f"**Uploaded file**  \n`{st.session_state[DATASET_FILENAME_KEY]}`")

with file_columns[1]:
    st.metric("File size", format_file_size(st.session_state[DATASET_SIZE_KEY]))

# Add an option to remove the uploaded dataset.
with file_columns[2]:
    if st.button("Remove dataset", type="secondary", use_container_width=True):
        remove_uploaded_dataset()
        st.rerun()


# Add a divider between file details and dataset analysis.
st.divider()


# Calculate basic information about the dataset.
overview_data = dataset_overview(dataframe)

# Store important dataset statistics.
overview = {
    "rows": overview_data["rows"],
    "columns": overview_data["columns"],
    "missing": overview_data["missing_values"],
    "duplicates": overview_data["duplicate_rows"],
}

# Display dataset statistics in four metric cards.
metric_columns = st.columns(4)

for column, label, value in zip(
    metric_columns,
    ["Total rows", "Total columns", "Missing values", "Duplicate rows"],
    [overview["rows"], overview["columns"], overview["missing"], overview["duplicates"]],
):
    column.metric(label, f"{value:,}")


# Create separate tabs for dataset analysis.
tab_overview, tab_preview, tab_mapping, tab_validation = st.tabs(
    ["Dataset overview", "Data preview", "Column mapping", "Validation"]
)


# Tab 1: Display column data types.
with tab_overview:
    st.subheader("Column data types")
    st.dataframe(overview_data["dtypes"], use_container_width=True, hide_index=True, height=360)


# Tab 2: Display dataset records and summary.
with tab_preview:
    st.subheader("First 20 records")

    # Show the first 20 rows of the dataset.
    st.dataframe(dataframe.head(20), use_container_width=True, height=440)

    # Allow users to inspect all column names.
    with st.expander("Inspect column names"):
        st.write(list(dataframe.columns))

    st.subheader("Basic dataset summary")

    # Calculate data type, non-empty and unique values for each column.
    summary = pd.DataFrame(
        {
            "Column": [str(column) for column in dataframe.columns],
            "Data type": [str(dtype) for dtype in dataframe.dtypes],
            "Non-null": [int(dataframe[column].notna().sum()) for column in dataframe.columns],
            "Unique values": [int(dataframe[column].nunique(dropna=True)) for column in dataframe.columns],
        }
    )

    # Display the dataset summary table.
    st.dataframe(summary, use_container_width=True, hide_index=True, height=360)


# Tab 3: Detect and manually select dataset columns.
with tab_mapping:
    st.subheader("Detected column mapping")

    # Automatically detect columns if mapping is not available.
    if not st.session_state[MAPPING_KEY]:
        st.session_state[MAPPING_KEY] = detect_column_mapping(dataframe)

    # Get available column names for selection.
    options = mapping_options(dataframe)
    selected_mapping: dict[str, str | None] = {}

    # Create two columns for mapping fields.
    mapping_columns = st.columns(2)

    # Display a dropdown for each required field.
    for index, (field, detected_column) in enumerate(st.session_state[MAPPING_KEY].items()):
        widget_key = f"shoppulse_mapping_{field.lower().replace(' ', '_')}"
        current_value = detected_column if detected_column in options else "— Not mapped —"
        default_index = options.index(current_value)

        with mapping_columns[index % 2]:
            selected = st.selectbox(field, options, index=default_index, key=widget_key)

        # Store the selected column mapping.
        selected_mapping[field] = None if selected == "— Not mapped —" else selected

    # Save the selected column mapping.
    if st.button("Save column mapping", type="primary"):
        st.session_state[MAPPING_KEY] = selected_mapping
        st.success("Column mapping saved for this session.", icon="✅")

    st.caption("Automatic detection uses common variations such as customer_id, Customer_ID and cust_id. Fields not present in a dataset can remain unmapped.")


# Tab 4: Check dataset quality and errors.
with tab_validation:
    st.subheader("Data validation")

    # Validate the dataset using the selected column mapping.
    validation = validate_dataset(dataframe, st.session_state[MAPPING_KEY] or detect_column_mapping(dataframe))

    # Display validation results in metric cards.
    validation_metrics = st.columns(3)
    validation_metrics[0].metric("Missing values", f"{validation['missing_value_total']:,}")
    validation_metrics[1].metric("Duplicate rows", f"{validation['duplicate_rows']:,}")
    validation_metrics[2].metric("Missing essential fields", f"{len(validation['missing_essential']):,}")

    # Check whether essential columns are available.
    if validation["missing_essential"]:
        st.warning("Essential fields not detected: " + ", ".join(validation["missing_essential"]), icon="⚠️")
    elif validation["empty_essential"]:
        st.warning("Essential fields are present but entirely empty: " + ", ".join(validation["empty_essential"]), icon="⚠️")
    else:
        st.success("All configured essential fields are present.", icon="✅")

    # Display missing values found in the dataset.
    if validation["missing_value_total"]:
        st.markdown("**Missing values by column**")
        st.dataframe(validation["missing_values"], use_container_width=True, hide_index=True)
    else:
        st.success("No missing values detected.", icon="✅")

    # Check for invalid date values.
    invalid_dates = validation["invalid_dates"]

    if not invalid_dates.empty and int(invalid_dates["Invalid values"].sum()) > 0:
        st.warning("Invalid dates were found in the detected order-date column.", icon="⚠️")
        st.dataframe(invalid_dates, use_container_width=True, hide_index=True)
    else:
        st.success("No invalid dates detected in the mapped order-date column.", icon="✅")

    # Check for incorrect numerical values.
    invalid_numerics = validation["invalid_numerics"]

    if not invalid_numerics.empty and int(invalid_numerics["Invalid values"].sum()) > 0:
        st.warning("Non-numeric values were found in mapped numerical fields.", icon="⚠️")
        st.dataframe(invalid_numerics, use_container_width=True, hide_index=True)
    else:
        st.success("No incorrect numerical values detected in mapped numerical fields.", icon="✅")

    # Inform users that original records are not modified.
    st.caption("Validation is report-only. ShopPulse does not silently delete, coerce or overwrite records.")
