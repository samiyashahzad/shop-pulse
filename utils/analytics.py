"""Non-destructive calculations used by the ShopPulse dashboard."""

from collections.abc import Mapping

import numpy as np
import pandas as pd


REVENUE_FIELDS = ("Revenue", "Sales Amount", "Total Amount")


def _mapped_column(dataframe: pd.DataFrame, mapping: Mapping[str, str | None], field: str) -> str | None:
    column = mapping.get(field)
    return str(column) if column is not None and str(column) in dataframe.columns else None


def _product_identifier_column(dataframe: pd.DataFrame, mapping: Mapping[str, str | None]) -> str | None:
    """Prefer a populated Product Name, then fall back to Product ID."""
    for field in ("Product Name", "Product ID"):
        column = _mapped_column(dataframe, mapping, field)
        if column and dataframe[column].notna().any():
            return column
    return None


def _numeric(series: pd.Series | None) -> pd.Series | None:
    if series is None:
        return None
    return pd.to_numeric(series, errors="coerce")


def _discounted_base(
    quantity: pd.Series,
    unit_price: pd.Series,
    discount: pd.Series | None,
) -> tuple[pd.Series, str]:
    base = quantity * unit_price
    if discount is None or discount.dropna().empty:
        return base, "Revenue calculated as quantity × unit price."

    numeric_discount = _numeric(discount)
    if numeric_discount is None or numeric_discount.dropna().empty:
        return base, "Discount was not numeric, so it was not applied."

    observed = numeric_discount.dropna()
    if (observed.ge(0) & observed.le(1)).all():
        adjusted = base * (1 - numeric_discount.fillna(0))
        return adjusted, "Revenue calculated as quantity × unit price, with discount interpreted as a 0–1 fraction."
    if observed.ge(0).all() and observed.le(100).all() and not ((observed.gt(0)) & (observed.lt(1))).any():
        adjusted = base * (1 - numeric_discount.fillna(0) / 100)
        return adjusted, "Revenue calculated as quantity × unit price, with discount interpreted as a percentage."
    return base, "Discount format was not understood, so it was not applied."


def _discount_details(
    quantity: pd.Series,
    unit_price: pd.Series,
    discount: pd.Series | None,
) -> tuple[pd.Series, pd.Series, str, str | None]:
    """Return gross amount, discounted amount, explanation, and detected format."""
    base = quantity * unit_price
    if discount is None or discount.dropna().empty:
        return base, base, "No discount column was mapped.", None
    numeric_discount = _numeric(discount)
    if numeric_discount is None or numeric_discount.dropna().empty:
        return base, base, "Discount values were not numeric.", None
    observed = numeric_discount.dropna()
    if (observed.ge(0) & observed.le(1)).all():
        return base, base * (1 - numeric_discount.fillna(0)), "Discount interpreted as a 0–1 fraction.", "fraction"
    if observed.ge(0).all() and observed.le(100).all() and not ((observed.gt(0)) & (observed.lt(1))).any():
        return base, base * (1 - numeric_discount.fillna(0) / 100), "Discount interpreted as a percentage.", "percentage"
    return base, base, "Discount format was ambiguous and was not applied.", None


def _allocate_repeated_order_revenue(
    dataframe: pd.DataFrame,
    raw_revenue: pd.Series,
    order_column: str | None,
    allocation_base: pd.Series | None,
) -> tuple[pd.Series, bool]:
    """Prevent repeated order-level totals from being counted once per product row."""
    if order_column is None:
        return raw_revenue, False

    allocated = raw_revenue.copy()
    detected_order_totals = False
    for _, index in dataframe.groupby(order_column, dropna=False).groups.items():
        if len(index) < 2:
            continue
        values = raw_revenue.loc[index]
        if values.isna().any() or values.nunique() != 1:
            continue

        detected_order_totals = True
        order_total = float(values.iloc[0])
        if allocation_base is not None:
            base_values = allocation_base.loc[index].fillna(0).clip(lower=0)
            base_total = float(base_values.sum())
        else:
            base_values = None
            base_total = 0.0

        if base_values is not None and base_total > 0:
            allocated.loc[index] = order_total * base_values / base_total
        else:
            allocated.loc[index] = order_total / len(index)
    return allocated, detected_order_totals


def build_analytics_frame(
    dataframe: pd.DataFrame,
    mapping: Mapping[str, str | None],
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Return a derived analysis frame while preserving the uploaded DataFrame."""
    working = dataframe.copy(deep=True)
    quantity_column = _mapped_column(dataframe, mapping, "Quantity")
    unit_price_column = _mapped_column(dataframe, mapping, "Unit Price")
    order_column = _mapped_column(dataframe, mapping, "Order ID")
    date_column = _mapped_column(dataframe, mapping, "Order Date")
    discount_column = _mapped_column(dataframe, mapping, "Discount")
    explicit_revenue_column = next(
        (_mapped_column(dataframe, mapping, field) for field in REVENUE_FIELDS if _mapped_column(dataframe, mapping, field)),
        None,
    )

    quantity = _numeric(dataframe[quantity_column]) if quantity_column else None
    unit_price = _numeric(dataframe[unit_price_column]) if unit_price_column else None
    allocation_base = None
    gross_revenue = pd.Series(np.nan, index=dataframe.index, dtype="float64")
    discount_format = None
    discount_note = "Discount analysis is unavailable because the discount format could not be understood."
    revenue_note = "Revenue is not available because no revenue, quantity, or unit price field was mapped."

    if explicit_revenue_column:
        raw_revenue = _numeric(dataframe[explicit_revenue_column])
        if quantity is not None and unit_price is not None:
            gross_revenue, allocation_base, discount_note, discount_format = _discount_details(
                quantity, unit_price, _numeric(dataframe[discount_column]) if discount_column else None
            )
        row_revenue, detected_order_totals = _allocate_repeated_order_revenue(
            dataframe, raw_revenue, order_column, allocation_base
        )
        revenue_note = f"Revenue uses the mapped '{explicit_revenue_column}' column."
        if detected_order_totals:
            revenue_note += " Repeated order-level values were allocated once per order to avoid double-counting."
    elif quantity is not None and unit_price is not None:
        gross_revenue, row_revenue, discount_note, discount_format = _discount_details(
            quantity, unit_price, _numeric(dataframe[discount_column]) if discount_column else None
        )
        revenue_note = f"Revenue calculated as quantity × unit price. {discount_note}"
    else:
        row_revenue = pd.Series(np.nan, index=dataframe.index, dtype="float64")

    working["__sp_quantity"] = quantity if quantity is not None else np.nan
    working["__sp_revenue"] = row_revenue
    working["__sp_revenue_before_discount"] = gross_revenue
    working["__sp_order_date"] = pd.to_datetime(dataframe[date_column], errors="coerce") if date_column else pd.NaT
    return working, {
        "revenue_available": bool(row_revenue.notna().any()),
        "revenue_note": revenue_note,
        "quantity_available": quantity is not None and bool(quantity.notna().any()),
        "unit_price_column": unit_price_column,
        "order_column": order_column,
        "customer_column": _mapped_column(dataframe, mapping, "Customer ID"),
        "product_column": _product_identifier_column(dataframe, mapping),
        "category_column": _mapped_column(dataframe, mapping, "Category"),
        "payment_column": _mapped_column(dataframe, mapping, "Payment Method"),
        "date_column": date_column,
        "discount_column": discount_column,
        "discount_format": discount_format,
        "discount_available": bool(discount_format and gross_revenue.notna().any()),
        "discount_note": discount_note,
    }


def filter_analytics_frame(
    analytics_frame: pd.DataFrame,
    info: Mapping[str, object],
    date_range: tuple[object, object] | None = None,
    category: str | None = None,
    payment_method: str | None = None,
    product: str | None = None,
    customer: str | None = None,
) -> pd.DataFrame:
    """Apply dashboard filters to a copy of the derived analysis frame."""
    filtered = analytics_frame.copy(deep=True)
    if date_range and info.get("date_column") and len(date_range) == 2:
        start = pd.Timestamp(date_range[0])
        end = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
        filtered = filtered[filtered["__sp_order_date"].between(start, end, inclusive="both")]

    category_column = info.get("category_column")
    if category and category != "All categories" and category_column:
        filtered = filtered[filtered[category_column].astype(str) == category]

    payment_column = info.get("payment_column")
    if payment_method and payment_method != "All payment methods" and payment_column:
        filtered = filtered[filtered[payment_column].astype(str) == payment_method]

    product_column = info.get("product_column")
    if product and product_column:
        filtered = filtered[filtered[product_column].astype(str).str.contains(product, case=False, na=False)]

    customer_column = info.get("customer_column")
    if customer and customer_column:
        filtered = filtered[filtered[customer_column].astype(str).str.contains(customer, case=False, na=False)]
    return filtered


def calculate_kpis(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, float | int | None]:
    """Calculate dashboard KPIs with unavailable metrics represented by None."""
    order_column = info.get("order_column")
    customer_column = info.get("customer_column")
    product_column = info.get("product_column")
    revenue_total = analytics_frame["__sp_revenue"].sum(min_count=1)
    quantity_total = analytics_frame["__sp_quantity"].sum(min_count=1)
    return {
        "Total Orders": int(analytics_frame[order_column].nunique(dropna=True)) if order_column else None,
        "Total Revenue": float(revenue_total) if info.get("revenue_available") and pd.notna(revenue_total) else None,
        "Total Customers": int(analytics_frame[customer_column].nunique(dropna=True)) if customer_column else None,
        "Total Products Sold": float(quantity_total) if info.get("quantity_available") and pd.notna(quantity_total) else None,
    }


def category_revenue(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> pd.DataFrame:
    category_column = info.get("category_column")
    if not category_column or not info.get("revenue_available"):
        return pd.DataFrame(columns=["Category", "Revenue"])
    result = analytics_frame.groupby(category_column, dropna=False)["__sp_revenue"].sum(min_count=1).reset_index()
    result.columns = ["Category", "Revenue"]
    result["Category"] = result["Category"].fillna("Uncategorized").astype(str)
    return result.sort_values("Revenue", ascending=False)


def average_order_value(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> float | None:
    """Calculate revenue divided by unique orders in the filtered data."""
    order_column = info.get("order_column")
    if not order_column or not info.get("revenue_available"):
        return None
    order_count = analytics_frame[order_column].nunique(dropna=True)
    revenue = analytics_frame["__sp_revenue"].sum(min_count=1)
    if order_count == 0 or pd.isna(revenue):
        return None
    return float(revenue / order_count)


def customer_purchase_frequency(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, object]:
    """Count unique orders per customer and summarize one-time/repeat customers."""
    customer_column = info.get("customer_column")
    order_column = info.get("order_column")
    empty = pd.DataFrame(columns=["Orders per customer", "Customers"])
    if not customer_column or not order_column:
        return {"distribution": empty, "one_time": None, "repeat": None, "repeat_percentage": None}

    customer_orders = (
        analytics_frame.dropna(subset=[customer_column, order_column])
        .groupby(customer_column)[order_column]
        .nunique()
    )
    if customer_orders.empty:
        return {"distribution": empty, "one_time": 0, "repeat": 0, "repeat_percentage": 0.0}

    distribution = customer_orders.value_counts().sort_index().rename_axis("Orders per customer").reset_index(name="Customers")
    one_time = int((customer_orders == 1).sum())
    repeat = int((customer_orders > 1).sum())
    return {
        "distribution": distribution,
        "one_time": one_time,
        "repeat": repeat,
        "repeat_percentage": float(repeat / len(customer_orders) * 100),
    }


def order_distribution(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, object]:
    """Return unique-order distribution by payment method, or category fallback."""
    order_column = info.get("order_column")
    if not order_column:
        return {"data": pd.DataFrame(columns=["Dimension", "Orders"]), "dimension": None}

    payment_column = info.get("payment_column")
    if payment_column and analytics_frame[payment_column].notna().any():
        order_dimension = (
            analytics_frame.dropna(subset=[order_column, payment_column])
            .groupby(order_column)[payment_column]
            .first()
            .value_counts()
            .rename_axis("Dimension")
            .reset_index(name="Orders")
        )
        return {"data": order_dimension, "dimension": "Payment Method"}

    category_column = info.get("category_column")
    if category_column and analytics_frame[category_column].notna().any():
        order_dimension = (
            analytics_frame.dropna(subset=[order_column, category_column])
            .groupby(order_column)[category_column]
            .first()
            .value_counts()
            .rename_axis("Dimension")
            .reset_index(name="Orders")
        )
        return {"data": order_dimension, "dimension": "Category"}

    return {"data": pd.DataFrame(columns=["Dimension", "Orders"]), "dimension": None}


def category_summary(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> pd.DataFrame:
    """Summarize unique orders, quantity, revenue, and AOV by category."""
    category_column = info.get("category_column")
    order_column = info.get("order_column")
    if not category_column:
        return pd.DataFrame(columns=["Category", "Unique Orders", "Quantity Sold", "Revenue", "Average Order Value"])

    grouped = analytics_frame.dropna(subset=[category_column]).groupby(category_column, dropna=False)
    result = grouped.size().rename("_rows").reset_index().rename(columns={category_column: "Category"})
    if order_column:
        order_counts = grouped[order_column].nunique(dropna=True).rename("Unique Orders").reset_index(drop=True)
        result["Unique Orders"] = order_counts
    if info.get("quantity_available"):
        result["Quantity Sold"] = grouped["__sp_quantity"].sum(min_count=1).reset_index(drop=True)
    if info.get("revenue_available"):
        result["Revenue"] = grouped["__sp_revenue"].sum(min_count=1).reset_index(drop=True)
    if "Revenue" in result.columns and "Unique Orders" in result.columns:
        result["Average Order Value"] = result["Revenue"] / result["Unique Orders"].replace(0, np.nan)
    return result.drop(columns=["_rows"]).sort_values("Category")


def top_products(analytics_frame: pd.DataFrame, info: Mapping[str, object], limit: int = 10) -> pd.DataFrame:
    product_column = info.get("product_column")
    if not product_column or not info.get("quantity_available") or not info.get("revenue_available"):
        return pd.DataFrame(columns=["Product", "Quantity sold", "Revenue"])
    grouped = analytics_frame.groupby(product_column, dropna=False).agg(
        **{
            "Quantity sold": ("__sp_quantity", "sum"),
            "Revenue": ("__sp_revenue", "sum"),
        }
    ).reset_index()
    grouped = grouped.rename(columns={product_column: "Product"})
    grouped["Product"] = grouped["Product"].fillna("Unknown product").astype(str)
    return grouped.sort_values(["Revenue", "Quantity sold"], ascending=False).head(limit)


def product_performance(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> pd.DataFrame:
    """Aggregate product performance from the filtered analysis frame."""
    product_column = info.get("product_column")
    if not product_column:
        return pd.DataFrame()

    grouped = analytics_frame.groupby(product_column, dropna=False)
    performance = pd.DataFrame({"Product": grouped.size().index})
    performance["Product"] = performance["Product"].fillna("Unknown product").astype(str)

    if info.get("category_column"):
        category_column = str(info["category_column"])
        categories = grouped[category_column].agg(
            lambda values: ", ".join(sorted({str(value) for value in values.dropna()})) or "Uncategorized"
        )
        performance["Category"] = categories.to_numpy()

    if info.get("quantity_available"):
        performance["Total Quantity Sold"] = grouped["__sp_quantity"].sum(min_count=1).to_numpy()

    if info.get("revenue_available"):
        performance["Total Revenue"] = grouped["__sp_revenue"].sum(min_count=1).to_numpy()

    unit_price_column = info.get("unit_price_column")
    if info.get("revenue_available") and info.get("quantity_available"):
        performance["Average Selling Price"] = (
            performance["Total Revenue"] / performance["Total Quantity Sold"].replace(0, np.nan)
        )
    elif unit_price_column:
        unit_prices = _numeric(analytics_frame[unit_price_column])
        performance["Average Selling Price"] = grouped[unit_price_column].agg(
            lambda values: _numeric(values).mean()
        ).to_numpy()

    return performance


def product_kpis(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, object]:
    """Calculate product overview KPIs from the filtered product set."""
    performance = product_performance(analytics_frame, info)
    if performance.empty:
        return {
            "unique_products": None,
            "best_selling_product": None,
            "highest_revenue_product": None,
            "average_revenue_per_product": None,
        }

    best_selling = None
    if "Total Quantity Sold" in performance and performance["Total Quantity Sold"].notna().any():
        row = performance.loc[performance["Total Quantity Sold"].idxmax()]
        best_selling = {"product": row["Product"], "value": float(row["Total Quantity Sold"])}

    highest_revenue = None
    if "Total Revenue" in performance and performance["Total Revenue"].notna().any():
        row = performance.loc[performance["Total Revenue"].idxmax()]
        highest_revenue = {"product": row["Product"], "value": float(row["Total Revenue"])}

    average_revenue = None
    if "Total Revenue" in performance and performance["Total Revenue"].notna().any():
        average_revenue = float(performance["Total Revenue"].mean())

    return {
        "unique_products": int(performance["Product"].nunique()),
        "best_selling_product": best_selling,
        "highest_revenue_product": highest_revenue,
        "average_revenue_per_product": average_revenue,
    }


def sales_trend(analytics_frame: pd.DataFrame, info: Mapping[str, object], aggregation: str) -> pd.DataFrame:
    if not info.get("date_column") or not info.get("revenue_available"):
        return pd.DataFrame(columns=["Date", "Revenue"])
    trend = analytics_frame.dropna(subset=["__sp_order_date"]).copy()
    if aggregation == "Day":
        trend["Date"] = trend["__sp_order_date"].dt.floor("D")
    elif aggregation == "Week":
        trend["Date"] = trend["__sp_order_date"].dt.to_period("W").dt.start_time
    else:
        trend["Date"] = trend["__sp_order_date"].dt.to_period("M").dt.start_time
    return trend.groupby("Date", as_index=False)["__sp_revenue"].sum(min_count=1).rename(columns={"__sp_revenue": "Revenue"})


def _rfm_score(series: pd.Series, higher_is_better: bool) -> pd.Series:
    """Create safe 1–4 quantile scores, handling small or tied datasets."""
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.dropna().nunique() < 2 or len(numeric.dropna()) < 2:
        return pd.Series(1, index=series.index, dtype="Int64")

    quantiles = min(4, len(numeric.dropna()))
    ranks = numeric.rank(method="first", ascending=not higher_is_better)
    buckets = pd.qcut(ranks, q=quantiles, labels=False, duplicates="drop")
    scores = pd.Series(buckets + 1, index=series.index, dtype="Int64")
    return scores.fillna(1)


def _rfm_category(row: pd.Series) -> str:
    """Assign transparent rule-based RFM categories from component scores."""
    recency = int(row["RFM Recency Score"])
    frequency = int(row["RFM Frequency Score"])
    monetary = int(row["RFM Monetary Score"])
    if monetary >= 3 and frequency >= 3 and recency >= 2:
        return "High-Value Customers"
    if frequency >= 3 and recency >= 2:
        return "Loyal Customers"
    if frequency >= 2 and recency >= 3:
        return "Potential Loyal Customers"
    if frequency >= 2 and recency <= 2:
        return "At-Risk Customers"
    return "Low-Activity Customers"


def customer_performance(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> pd.DataFrame:
    """Aggregate customer metrics and optional RFM values from filtered rows."""
    customer_column = info.get("customer_column")
    if not customer_column:
        return pd.DataFrame()

    customer_frame = analytics_frame.dropna(subset=[customer_column])
    grouped = customer_frame.groupby(customer_column, dropna=False)
    performance = pd.DataFrame({"Customer ID": grouped.size().index.astype(str)})
    order_column = info.get("order_column")
    if order_column:
        performance["Unique Orders"] = grouped[order_column].nunique(dropna=True).to_numpy()
    if info.get("revenue_available"):
        performance["Total Spending"] = grouped["__sp_revenue"].sum(min_count=1).to_numpy()
    if "Total Spending" in performance.columns and "Unique Orders" in performance.columns:
        performance["Average Order Value"] = performance["Total Spending"] / performance["Unique Orders"].replace(0, np.nan)

    date_column = info.get("date_column")
    if date_column:
        performance["Last Purchase Date"] = grouped["__sp_order_date"].max().to_numpy()

    rfm_available = bool(
        order_column
        and date_column
        and info.get("revenue_available")
        and customer_frame["__sp_order_date"].notna().any()
    )
    if rfm_available:
        latest_date = customer_frame["__sp_order_date"].max()
        performance["Recency"] = (latest_date - performance["Last Purchase Date"]).dt.days
        performance["Frequency"] = performance["Unique Orders"]
        performance["Monetary"] = performance["Total Spending"]
        performance["RFM Recency Score"] = _rfm_score(performance["Recency"], higher_is_better=False)
        performance["RFM Frequency Score"] = _rfm_score(performance["Frequency"], higher_is_better=True)
        performance["RFM Monetary Score"] = _rfm_score(performance["Monetary"], higher_is_better=True)
        performance["RFM Category"] = performance.apply(_rfm_category, axis=1)
    return performance


def customer_kpis(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, float | int | None]:
    """Calculate customer overview KPIs from the filtered customer set."""
    performance = customer_performance(analytics_frame, info)
    if performance.empty:
        return {
            "unique_customers": None,
            "average_spending": None,
            "average_orders": None,
            "repeat_rate": None,
        }

    customers = len(performance)
    average_spending = None
    if "Total Spending" in performance and performance["Total Spending"].notna().any():
        average_spending = float(performance["Total Spending"].sum(min_count=1) / customers)

    average_orders = None
    repeat_rate = None
    if "Unique Orders" in performance:
        order_values = performance["Unique Orders"].dropna()
        if not order_values.empty:
            average_orders = float(order_values.sum() / customers)
            repeat_rate = float((order_values > 1).sum() / customers * 100)

    return {
        "unique_customers": customers,
        "average_spending": average_spending,
        "average_orders": average_orders,
        "repeat_rate": repeat_rate,
    }


def sales_period_summary(analytics_frame: pd.DataFrame, info: Mapping[str, object], aggregation: str) -> pd.DataFrame:
    """Aggregate the filtered frame by day, week, or month without changing source data."""
    if not info.get("date_column"):
        return pd.DataFrame(columns=["Period", "Unique Orders", "Quantity Sold", "Total Revenue", "Average Order Value"])
    sales = analytics_frame.dropna(subset=["__sp_order_date"]).copy()
    if sales.empty:
        return pd.DataFrame(columns=["Period", "Unique Orders", "Quantity Sold", "Total Revenue", "Average Order Value"])
    if aggregation == "Daily":
        sales["Period"] = sales["__sp_order_date"].dt.floor("D")
    elif aggregation == "Weekly":
        sales["Period"] = sales["__sp_order_date"].dt.to_period("W").dt.start_time
    else:
        sales["Period"] = sales["__sp_order_date"].dt.to_period("M").dt.start_time

    grouped = sales.groupby("Period", dropna=False)
    result = pd.DataFrame(index=grouped.size().index)
    order_column = info.get("order_column")
    if order_column:
        result["Unique Orders"] = grouped[order_column].nunique(dropna=True)
    if info.get("quantity_available"):
        result["Quantity Sold"] = grouped["__sp_quantity"].sum(min_count=1)
    if info.get("revenue_available"):
        result["Total Revenue"] = grouped["__sp_revenue"].sum(min_count=1)
    result = result.reset_index().rename(columns={"index": "Period"})
    if "Total Revenue" in result and "Unique Orders" in result:
        result["Average Order Value"] = result["Total Revenue"] / result["Unique Orders"].replace(0, np.nan)
    return result.sort_values("Period")


def payment_method_analysis(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, object]:
    """Summarize payment methods only when each order has unambiguous attribution."""
    order_column = info.get("order_column")
    payment_column = info.get("payment_column")
    if not order_column or not payment_column:
        return {"available": False, "message": "Payment analysis requires mapped Order ID and Payment Method columns."}
    methods = analytics_frame.dropna(subset=[order_column, payment_column]).copy()
    if methods.empty:
        return {"available": False, "message": "No payment method values are available after filtering."}
    method_counts = methods.groupby(order_column)[payment_column].nunique(dropna=True)
    if method_counts.gt(1).any():
        return {
            "available": False,
            "message": "Some selected orders contain multiple payment methods, so unique-order and revenue attribution are not shown to avoid assigning an order to the wrong method.",
        }
    methods["Payment Method"] = methods[payment_column].astype(str)
    orders = methods.groupby([order_column, "Payment Method"], as_index=False).size()
    order_counts = orders.groupby("Payment Method", as_index=False)[order_column].nunique().rename(columns={order_column: "Unique Orders"})
    revenue = methods.groupby("Payment Method", as_index=False)["__sp_revenue"].sum(min_count=1).rename(columns={"__sp_revenue": "Revenue"})
    summary = order_counts.merge(revenue, on="Payment Method", how="outer")
    return {"available": True, "summary": summary.sort_values("Unique Orders", ascending=False), "message": ""}


def sales_growth_comparison(
    analytics_frame: pd.DataFrame,
    info: Mapping[str, object],
    date_range: tuple[object, object] | None,
) -> dict[str, object]:
    """Compare the selected date period with the immediately preceding equivalent period."""
    if not date_range or len(date_range) != 2 or not info.get("date_column") or not info.get("revenue_available"):
        return {"available": False, "message": "Growth comparison requires a valid date range, Order Date, and revenue."}
    start, end = pd.Timestamp(date_range[0]).normalize(), pd.Timestamp(date_range[1]).normalize()
    if end < start:
        start, end = end, start
    days = (end - start).days + 1
    previous_end = start - pd.Timedelta(days=1)
    previous_start = previous_end - pd.Timedelta(days=days - 1)
    dates = analytics_frame["__sp_order_date"]
    current = analytics_frame.loc[dates.between(start, end + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)), "__sp_revenue"].sum(min_count=1)
    previous = analytics_frame.loc[dates.between(previous_start, previous_end + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)), "__sp_revenue"].sum(min_count=1)
    if pd.isna(current) or pd.isna(previous) or previous == 0:
        return {"available": False, "current_revenue": current, "previous_revenue": previous, "message": "Growth comparison is unavailable because both periods need valid revenue and the previous period must be non-zero."}
    return {
        "available": True,
        "current_revenue": float(current),
        "previous_revenue": float(previous),
        "growth_percentage": float((current - previous) / previous * 100),
        "current_label": f"{start.date()} to {end.date()}",
        "previous_label": f"{previous_start.date()} to {previous_end.date()}",
        "message": "",
    }


def discount_analysis(analytics_frame: pd.DataFrame, info: Mapping[str, object]) -> dict[str, object]:
    """Compare gross and recorded revenue only when discount semantics are understood."""
    if not info.get("discount_available"):
        return {"available": False, "message": info.get("discount_note", "Discount analysis is unavailable.")}
    before = analytics_frame["__sp_revenue_before_discount"].sum(min_count=1)
    after = analytics_frame["__sp_revenue"].sum(min_count=1)
    discount_column = info.get("discount_column")
    values = _numeric(analytics_frame[discount_column]) if discount_column else None
    if pd.isna(before) or pd.isna(after) or values is None or values.dropna().empty:
        return {"available": False, "message": "No usable discount values remain after filtering."}
    average = float(values.mean() * 100 if info.get("discount_format") == "fraction" else values.mean())
    return {
        "available": True,
        "before": float(before),
        "after": float(after),
        "savings": float(before - after),
        "average_discount_percent": average,
        "format": info.get("discount_format"),
    }
