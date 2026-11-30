"""File loading and Streamlit session-state helpers for ShopPulse."""

from io import BytesIO
import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
DATASET_KEY = "shoppulse_dataset"
DATASET_SIGNATURE_KEY = "shoppulse_dataset_signature"
DATASET_FILENAME_KEY = "shoppulse_dataset_filename"
DATASET_SIZE_KEY = "shoppulse_dataset_size"
DATASET_EXTENSION_KEY = "shoppulse_dataset_extension"
MAPPING_KEY = "shoppulse_column_mapping"
UPLOAD_WIDGET_VERSION_KEY = "shoppulse_upload_widget_version"


def initialize_session_state() -> None:
    """Create the shared dataset state without overwriting an active upload."""
    defaults = {
        DATASET_KEY: None,
        DATASET_SIGNATURE_KEY: None,
        DATASET_FILENAME_KEY: None,
        DATASET_SIZE_KEY: 0,
        DATASET_EXTENSION_KEY: None,
        MAPPING_KEY: {},
        UPLOAD_WIDGET_VERSION_KEY: 0,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def format_file_size(size_bytes: int) -> str:
    """Return a human-readable file size."""
    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size_bytes} B"


def uploaded_file_signature(uploaded_file) -> str:
    """Build a content-aware signature so replacements are detected reliably."""
    raw_bytes = uploaded_file.getvalue()
    digest = hashlib.sha256(raw_bytes).hexdigest()
    return f"{uploaded_file.name}:{digest}"


def _read_csv(raw_bytes: bytes) -> pd.DataFrame:
    """Read a CSV with a small encoding fallback for common exports."""
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
        try:
            return pd.read_csv(BytesIO(raw_bytes), encoding=encoding)
        except UnicodeDecodeError as error:
            last_error = error
    raise ValueError("The CSV encoding could not be decoded.") from last_error


def read_uploaded_file(uploaded_file) -> pd.DataFrame:
    """Read a supported Streamlit UploadedFile without changing its contents."""
    filename = str(getattr(uploaded_file, "name", ""))
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file format. Please upload one of: {supported}.")

    raw_bytes = uploaded_file.getvalue()
    if not raw_bytes:
        raise ValueError("The uploaded file is empty.")

    try:
        if extension == ".csv":
            dataframe = _read_csv(raw_bytes)
        else:
            dataframe = pd.read_excel(BytesIO(raw_bytes))
    except (ImportError, ModuleNotFoundError) as error:
        raise ValueError("The Excel reader dependency is unavailable. Reinstall requirements.txt and try again.") from error
    except Exception as error:
        raise ValueError(f"The file could not be read. It may be corrupted or incorrectly formatted: {error}") from error

    if dataframe.empty and len(dataframe.columns) == 0:
        raise ValueError("The uploaded file does not contain a readable table.")
    return dataframe


def store_uploaded_dataset(dataframe: pd.DataFrame, uploaded_file) -> None:
    """Store an uploaded DataFrame and metadata for use across pages."""
    initialize_session_state()
    filename = str(uploaded_file.name)
    raw_size = len(uploaded_file.getvalue())
    extension = Path(filename).suffix.lower()
    signature = uploaded_file_signature(uploaded_file)

    st.session_state[DATASET_KEY] = dataframe.copy(deep=True)
    st.session_state[DATASET_SIGNATURE_KEY] = signature
    st.session_state[DATASET_FILENAME_KEY] = filename
    st.session_state[DATASET_SIZE_KEY] = raw_size
    st.session_state[DATASET_EXTENSION_KEY] = extension
    st.session_state[MAPPING_KEY] = {}

    # Clear stale manual mapping widget values when a replacement file arrives.
    for key in list(st.session_state):
        if str(key).startswith("shoppulse_mapping_"):
            del st.session_state[key]


def get_uploaded_dataset() -> pd.DataFrame | None:
    """Return the uploaded dataset, if one exists in this session."""
    initialize_session_state()
    return st.session_state.get(DATASET_KEY)


def remove_uploaded_dataset() -> None:
    """Remove the active dataset and reset the uploader widget."""
    initialize_session_state()
    st.session_state[DATASET_KEY] = None
    st.session_state[DATASET_SIGNATURE_KEY] = None
    st.session_state[DATASET_FILENAME_KEY] = None
    st.session_state[DATASET_SIZE_KEY] = 0
    st.session_state[DATASET_EXTENSION_KEY] = None
    st.session_state[MAPPING_KEY] = {}
    st.session_state[UPLOAD_WIDGET_VERSION_KEY] += 1
