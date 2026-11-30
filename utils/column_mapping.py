"""Automatic and manual dataset column mapping for ShopPulse."""

import re

import pandas as pd


FIELD_ALIASES = {
    "Order ID": ["order id", "order_id", "orderid", "order no", "order number", "transaction id", "invoice id"],
    "Customer ID": ["customer id", "customer_id", "customerid", "cust id", "cust_id", "custid", "client id"],
    "Product ID": ["product id", "product_id", "productid", "prod id", "prod_id", "item id", "sku", "sku id"],
    "Product Name": ["product name", "product_name", "productname", "prod name", "item name", "item"],
    "Category": ["category", "product category", "product_category", "department", "segment"],
    "Order Date": ["order date", "order_date", "orderdate", "date", "purchase date", "transaction date"],
    "Quantity": ["quantity", "qty", "order quantity", "units", "units sold"],
    "Unit Price": ["unit price", "unit_price", "unitprice", "price", "selling price", "item price"],
    "Discount": ["discount", "discount rate", "discount_rate", "discount percent", "discount_pct"],
    "Payment Method": ["payment method", "payment_method", "paymentmethod", "payment type", "payment_type", "pay method"],
    "City": ["city", "customer city", "shipping city", "billing city"],
    "Revenue": ["revenue", "total revenue", "sales", "sales amount", "total sales", "net sales", "revenue amount"],
    "Sales Amount": ["sales amount", "sales_value", "sales value", "gross sales", "net sales amount"],
    "Total Amount": ["total amount", "order total", "order amount", "invoice total", "transaction amount"],
}


def normalize_column_name(name: object) -> str:
    """Normalize separators, spacing and case for reliable comparisons."""
    return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())


NORMALIZED_ALIASES = {
    field: {normalize_column_name(alias) for alias in aliases}
    for field, aliases in FIELD_ALIASES.items()
}


def detect_column_mapping(dataframe: pd.DataFrame) -> dict[str, str | None]:
    """Detect known business fields using exact normalized alias matches."""
    columns = [str(column) for column in dataframe.columns]
    normalized_columns = {column: normalize_column_name(column) for column in columns}
    mapping: dict[str, str | None] = {}
    used_columns: set[str] = set()

    for field, aliases in NORMALIZED_ALIASES.items():
        mapping[field] = None
        for column in columns:
            if column in used_columns:
                continue
            if normalized_columns[column] in aliases:
                mapping[field] = column
                used_columns.add(column)
                break
    return mapping


def mapping_options(dataframe: pd.DataFrame) -> list[str]:
    """Return stable manual-mapping options for a DataFrame."""
    return ["— Not mapped —", *[str(column) for column in dataframe.columns]]
