"""Deterministic, non-ML business insight rules for ShopPulse."""

import pandas as pd

from utils.analytics import (
    category_summary,
    customer_performance,
    customer_purchase_frequency,
    discount_analysis,
    payment_method_analysis,
    product_performance,
    sales_period_summary,
)


def _money(value: object) -> str:
    return f"${float(value):,.2f}"


def _pct(value: object) -> str:
    return f"{float(value):,.1f}%"


def _card(title: str, category: str, finding: str, explanation: str, recommendation: str = "", tone: str = "neutral", limitation: str = "") -> dict[str, str]:
    return {
        "title": title,
        "category": category,
        "finding": finding,
        "explanation": explanation,
        "recommendation": recommendation,
        "tone": tone,
        "limitation": limitation,
    }


def generate_business_insights(frame: pd.DataFrame, info: dict[str, object]) -> list[dict[str, str]]:
    """Generate only observations supported by the supplied filtered frame."""
    insights: list[dict[str, str]] = []

    # Sales and time-based observations use equivalent adjacent reporting periods.
    if info.get("revenue_available") and info.get("date_column"):
        periods = sales_period_summary(frame, info, "Monthly")
        if len(periods) >= 1 and "Total Revenue" in periods:
            strongest = periods.loc[periods["Total Revenue"].idxmax()]
            insights.append(_card(
                "Strongest revenue period", "Sales",
                f"{strongest['Period'].strftime('%b %Y')} generated {_money(strongest['Total Revenue'])}.",
                "This is the highest monthly revenue total in the selected data.",
                "Review the products and categories contributing to this period.", "positive",
            ))
        if len(periods) >= 2:
            current, previous = periods.iloc[-1], periods.iloc[-2]
            current_revenue, previous_revenue = current["Total Revenue"], previous["Total Revenue"]
            if pd.notna(current_revenue) and pd.notna(previous_revenue) and previous_revenue != 0:
                change = (current_revenue - previous_revenue) / previous_revenue * 100
                direction = "increased" if change >= 0 else "decreased"
                insights.append(_card(
                    "Revenue movement", "Sales",
                    f"Revenue {direction} {_pct(abs(change))} from {previous['Period'].strftime('%b %Y')} to {current['Period'].strftime('%b %Y')}.",
                    f"The comparison uses two adjacent, equivalent monthly periods: {_money(previous_revenue)} versus {_money(current_revenue)}.",
                    "Use the period filters and category breakdown to investigate the movement.", "positive" if change >= 0 else "caution",
                ))
            if "Unique Orders" in periods and periods.iloc[-2]["Unique Orders"] != 0:
                order_change = (current["Unique Orders"] - previous["Unique Orders"]) / previous["Unique Orders"] * 100
                insights.append(_card(
                    "Order volume movement", "Sales",
                    f"Unique orders changed by {_pct(abs(order_change))} in the latest month.",
                    f"The latest period contains {int(current['Unique Orders'])} unique orders versus {int(previous['Unique Orders'])} in the prior equivalent period.",
                    "Compare customer and product filters to identify the source of the change.", "positive" if order_change >= 0 else "caution",
                ))
    if info.get("revenue_available") and info.get("order_column"):
        orders = frame[info["order_column"]].nunique(dropna=True)
        revenue = frame["__sp_revenue"].sum(min_count=1)
        if orders and pd.notna(revenue):
            insights.append(_card(
                "Average order value", "Sales", f"Filtered average order value is {_money(revenue / orders)}.",
                "Calculated as valid filtered revenue divided by unique Order IDs.",
                "Use this as a baseline when reviewing product mix and customer segments.", "neutral",
            ))

    performance = product_performance(frame, info)
    if not performance.empty:
        if "Total Revenue" in performance and performance["Total Revenue"].notna().any():
            row = performance.loc[performance["Total Revenue"].idxmax()]
            total = performance["Total Revenue"].sum(min_count=1)
            contribution = row["Total Revenue"] / total * 100 if total else None
            insights.append(_card(
                "Highest-revenue product", "Products", f"{row['Product']} generated {_money(row['Total Revenue'])}.",
                f"It represents {_pct(contribution)} of filtered product revenue." if contribution is not None else "Revenue contribution could not be calculated.",
                "Check inventory and availability for this product.", "positive",
            ))
        if "Total Quantity Sold" in performance and performance["Total Quantity Sold"].notna().any():
            row = performance.loc[performance["Total Quantity Sold"].idxmax()]
            insights.append(_card(
                "Highest-quantity product", "Products", f"{row['Product']} sold {row['Total Quantity Sold']:,.0f} units.",
                "This is the largest quantity total among products in the selected data.",
                "Review whether high unit movement is supported by sufficient stock.", "positive",
            ))
        if len(performance) >= 3 and "Total Revenue" in performance:
            low = performance.sort_values("Total Revenue", ascending=True).iloc[0]
            insights.append(_card(
                "Lowest revenue product", "Products", f"{low['Product']} recorded {_money(low['Total Revenue'])}.",
                "This is the lowest revenue total among the represented products; it is not a profitability judgement because cost data is unavailable.",
                "Review product visibility and demand before making assortment decisions.", "caution",
                "Cost and margin fields were not used, so profitability cannot be inferred.",
            ))
    else:
        insights.append(_card("Product insights unavailable", "Products", "No mapped Product Name or Product ID is available.", "Product-level findings require a usable product identifier.", tone="caution"))

    customer_frequency = customer_purchase_frequency(frame, info)
    if customer_frequency.get("repeat_percentage") is not None:
        insights.append(_card(
            "Repeat customer rate", "Customers", f"{_pct(customer_frequency['repeat_percentage'])} of customers placed more than one order.",
            f"There are {customer_frequency['repeat']} repeat customers and {customer_frequency['one_time']} one-time customers in the selected data.",
            "Consider retention messaging for one-time customers.", "positive" if customer_frequency["repeat_percentage"] >= 25 else "caution",
        ))
    customer_table = customer_performance(frame, info)
    if not customer_table.empty and "Total Spending" in customer_table:
        top = customer_table.loc[customer_table["Total Spending"].idxmax()]
        insights.append(_card(
            "Highest-spending customer", "Customers", f"Customer {top['Customer ID']} spent {_money(top['Total Spending'])}.",
            "This is the highest filtered customer spending total; only the mapped customer identifier is shown.",
            "Review service and retention opportunities for high-value customers.", "positive",
        ))
        if "RFM Category" in customer_table:
            group = customer_table["RFM Category"].value_counts().idxmax()
            count = int((customer_table["RFM Category"] == group).sum())
            insights.append(_card("Largest RFM group", "Customers", f"{group} is the largest group with {count} customers.", "RFM categories use the existing transparent recency, frequency, and monetary scoring logic.", "Use the Customer Analytics page to inspect the group composition.", "neutral"))
    elif not info.get("customer_column"):
        insights.append(_card("Customer insights unavailable", "Customers", "Customer-level findings cannot be calculated.", "A mapped Customer ID column is required.", tone="caution"))

    categories = category_summary(frame, info)
    if not categories.empty:
        if "Revenue" in categories and categories["Revenue"].notna().any():
            top = categories.loc[categories["Revenue"].idxmax()]
            total = categories["Revenue"].sum(min_count=1)
            contribution = top["Revenue"] / total * 100 if total else None
            insights.append(_card("Leading category", "Categories", f"{top['Category']} generated {_money(top['Revenue'])}.", f"Its revenue contribution is {_pct(contribution)} of categorized revenue." if contribution is not None else "Revenue contribution is unavailable.", "Prioritize this category in performance reviews.", "positive"))
        if "Unique Orders" in categories and categories["Unique Orders"].notna().any():
            top = categories.loc[categories["Unique Orders"].idxmax()]
            insights.append(_card("Highest order-volume category", "Categories", f"{top['Category']} appears in {int(top['Unique Orders'])} unique orders.", "Orders are counted by unique Order ID within each category.", "Compare its average order value with other categories.", "neutral"))
    elif not info.get("category_column"):
        insights.append(_card("Category insights unavailable", "Categories", "Category-level findings cannot be calculated.", "A mapped Category column is required.", tone="caution"))

    discount = discount_analysis(frame, info)
    if discount.get("available"):
        insights.append(_card("Average discount", "Discounts", f"Average discount is {_pct(discount['average_discount_percent'])}.", f"Discount values were interpreted as {discount['format']} values; recorded revenue was {_money(discount['after'])} versus gross calculated revenue of {_money(discount['before'])}.", "Compare discount levels with product and category mix; this does not establish causation.", "neutral"))
        column = info.get("discount_column")
        if column:
            values = pd.to_numeric(frame[column], errors="coerce")
            discounted = frame.loc[values.gt(0), "__sp_revenue"].sum(min_count=1)
            non_discounted = frame.loc[values.eq(0), "__sp_revenue"].sum(min_count=1)
            if pd.notna(discounted) and pd.notna(non_discounted):
                insights.append(_card("Discounted transaction comparison", "Discounts", f"Discounted rows represent {_money(discounted)} in recorded revenue; non-discounted rows represent {_money(non_discounted)}.", "This is a descriptive comparison of the selected rows, not evidence that discounts caused the difference.", "Investigate transaction volume and product mix before changing discount policy.", "neutral"))
    else:
        insights.append(_card("Discount insights unavailable", "Discounts", "Discount findings were not generated.", discount.get("message", "Discount values were unavailable or ambiguous."), tone="caution"))

    payment = payment_method_analysis(frame, info)
    if payment.get("available"):
        table = payment["summary"]
        if not table.empty:
            top = table.iloc[0]
            total_orders = table["Unique Orders"].sum()
            share = top["Unique Orders"] / total_orders * 100 if total_orders else None
            insights.append(_card("Most-used payment method", "Payments", f"{top['Payment Method']} is used in {int(top['Unique Orders'])} unique orders.", f"It represents {_pct(share)} of payment-attributed orders." if share is not None else "Order share is unavailable.", "Review this method when prioritizing checkout testing.", "neutral"))
    else:
        insights.append(_card("Payment insights limited", "Payments", "Payment-level revenue and order findings were not generated.", payment.get("message", "Payment data is unavailable."), tone="caution", limitation="Orders with multiple payment methods are not assigned to a single method."))

    return insights
