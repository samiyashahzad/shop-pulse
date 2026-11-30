"""Non-destructive dataset profiling and validation for ShopPulse."""

import pandas as pd


ESSENTIAL_FIELDS = ["Order ID", "Customer ID", "Order Date", "Quantity", "Unit Price"]
PRODUCT_IDENTIFIER_FIELDS = ("Product Name", "Product ID")
NUMERIC_FIELDS = ["Quantity", "Unit Price", "Discount"]


def dataset_overview(dataframe: pd.DataFrame) -> dict[str, object]:
    """Build high-level metrics without modifying the source DataFrame."""
    dtype_table = pd.DataFrame(
        {
            "Column": [str(column) for column in dataframe.columns],
            "Data type": [str(dtype) for dtype in dataframe.dtypes],
            "Non-null values": [int(dataframe[column].notna().sum()) for column in dataframe.columns],
        }
    )
    return {
        "rows": int(len(dataframe)),
        "columns": int(len(dataframe.columns)),
        "missing_values": int(dataframe.isna().sum().sum()),
        "duplicate_rows": int(dataframe.duplicated().sum()),
        "dtypes": dtype_table,
    }


def _invalid_numeric_count(series: pd.Series) -> int:
    converted = pd.to_numeric(series, errors="coerce")
    invalid = series.notna() & converted.isna()
    return int(invalid.sum())


def validate_dataset(dataframe: pd.DataFrame, mapping: dict[str, str | None]) -> dict[str, object]:
    """Return validation findings while leaving the uploaded data untouched."""
    missing_by_column = dataframe.isna().sum()
    missing_values = pd.DataFrame(
        {
            "Column": [str(column) for column in missing_by_column[missing_by_column > 0].index],
            "Missing values": [int(value) for value in missing_by_column[missing_by_column > 0].values],
        }
    )

    invalid_dates: list[dict[str, object]] = []
    date_column = mapping.get("Order Date")
    if date_column and date_column in dataframe.columns:
        series = dataframe[date_column]
        parsed = pd.to_datetime(series, errors="coerce")
        invalid_mask = series.notna() & parsed.isna()
        invalid_dates.append({"Column": str(date_column), "Invalid values": int(invalid_mask.sum())})

    invalid_numerics: list[dict[str, object]] = []
    for field in NUMERIC_FIELDS:
        column = mapping.get(field)
        if column and column in dataframe.columns:
            invalid_count = _invalid_numeric_count(dataframe[column])
            invalid_numerics.append({"Field": field, "Column": str(column), "Invalid values": invalid_count})

    missing_essential = [field for field in ESSENTIAL_FIELDS if not mapping.get(field)]
    mapped_product_columns = [
        mapping.get(field)
        for field in PRODUCT_IDENTIFIER_FIELDS
        if mapping.get(field) and mapping.get(field) in dataframe.columns
    ]
    product_data_available = any(dataframe[column].notna().any() for column in mapped_product_columns)
    if not product_data_available:
        missing_essential.append("Product Name or Product ID")

    empty_essential = []
    for field in ESSENTIAL_FIELDS:
        column = mapping.get(field)
        if column and column in dataframe.columns and dataframe[column].isna().all():
            empty_essential.append(field)

    if mapped_product_columns and not product_data_available:
        empty_essential.append("Product Name or Product ID")

    return {
        "missing_values": missing_values,
        "missing_value_total": int(dataframe.isna().sum().sum()),
        "duplicate_rows": int(dataframe.duplicated().sum()),
        "invalid_dates": pd.DataFrame(invalid_dates),
        "invalid_numerics": pd.DataFrame(invalid_numerics),
        "missing_essential": missing_essential,
        "empty_essential": empty_essential,
    }
