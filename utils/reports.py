"""Local report assembly and export helpers for ShopPulse."""

from datetime import datetime
from io import BytesIO

import pandas as pd

from utils.analytics import (
    category_summary,
    customer_kpis,
    customer_performance,
    product_performance,
    sales_period_summary,
)


def build_report_tables(frame: pd.DataFrame, info: dict[str, object], insights: list[dict[str, str]]) -> tuple[dict[str, object], dict[str, pd.DataFrame]]:
    """Build report-ready tables from the already-filtered analysis frame."""
    order_column = info.get("order_column")
    customer_column = info.get("customer_column")
    revenue = frame["__sp_revenue"].sum(min_count=1) if info.get("revenue_available") else None
    orders = frame[order_column].nunique(dropna=True) if order_column else None
    customers = frame[customer_column].nunique(dropna=True) if customer_column else None
    summary = {
        "Total Revenue": float(revenue) if pd.notna(revenue) else None,
        "Total Orders": int(orders) if orders is not None else None,
        "Total Customers": int(customers) if customers is not None else None,
        "Average Order Value": float(revenue / orders) if revenue is not None and pd.notna(revenue) and orders else None,
        "Report Generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    tables: dict[str, pd.DataFrame] = {}
    sales = sales_period_summary(frame, info, "Monthly")
    if not sales.empty:
        tables["Sales Summary"] = sales
    products = product_performance(frame, info)
    if not products.empty:
        tables["Product Performance"] = products.sort_values("Total Revenue", ascending=False) if "Total Revenue" in products else products
    categories = category_summary(frame, info)
    if not categories.empty:
        tables["Category Performance"] = categories
    customers_table = customer_performance(frame, info)
    if not customers_table.empty:
        tables["Customer Performance"] = customers_table
        if "RFM Category" in customers_table:
            tables["RFM Analysis"] = customers_table[["Customer ID", "Recency", "Frequency", "Monetary", "RFM Category"]].copy()
    if insights:
        tables["Business Insights"] = pd.DataFrame(insights)
    return summary, tables


def _clean_table(table: pd.DataFrame) -> pd.DataFrame:
    result = table.copy()
    for column in result.columns:
        if pd.api.types.is_datetime64_any_dtype(result[column]):
            result[column] = result[column].dt.strftime("%Y-%m-%d")
    return result


def build_excel(summary: dict[str, object], tables: dict[str, pd.DataFrame], filter_description: str) -> bytes:
    """Return a formatted Excel workbook in memory."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        workbook = writer.book
        title_format = workbook.add_format({"bold": True, "font_size": 16, "font_color": "#3B4056"})
        header_format = workbook.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#7367F0", "border": 0})
        note_format = workbook.add_format({"italic": True, "font_color": "#A5A3AE"})
        summary_frame = pd.DataFrame({"Metric": list(summary.keys()), "Value": list(summary.values())})
        summary_frame.to_excel(writer, sheet_name="Executive Summary", index=False, startrow=3)
        sheet = writer.sheets["Executive Summary"]
        sheet.write("A1", "ShopPulse Business Report", title_format)
        sheet.write("A2", filter_description, note_format)
        sheet.set_column("A:A", 28)
        sheet.set_column("B:B", 28)
        for col in range(2):
            sheet.write(3, col, summary_frame.columns[col], header_format)

        for name, table in tables.items():
            safe_name = name[:31]
            cleaned = _clean_table(table)
            cleaned.to_excel(writer, sheet_name=safe_name, index=False)
            worksheet = writer.sheets[safe_name]
            worksheet.freeze_panes(1, 0)
            worksheet.autofilter(0, 0, max(len(cleaned), 1), max(len(cleaned.columns) - 1, 0))
            for col, value in enumerate(cleaned.columns):
                worksheet.write(0, col, value, header_format)
                width = min(max(len(str(value)) + 2, *(cleaned[value].astype(str).str.len().head(100).tolist() or [0])) + 2, 36)
                worksheet.set_column(col, col, width)
    return output.getvalue()


def build_csv(table: pd.DataFrame) -> bytes:
    return _clean_table(table).to_csv(index=False).encode("utf-8-sig")


def _fmt(value: object, money: bool = False) -> str:
    if value is None or pd.isna(value):
        return "Not available"
    return f"${float(value):,.2f}" if money else f"{value:,}" if isinstance(value, (int, float)) else str(value)


def build_pdf(summary: dict[str, object], tables: dict[str, pd.DataFrame], insights: list[dict[str, str]], filter_description: str) -> bytes:
    """Create a readable local PDF with tables and rule-based findings."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm, topMargin=16 * mm, bottomMargin=16 * mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], alignment=TA_CENTER, fontSize=27, leading=33, textColor=colors.HexColor("#3B4056"), spaceAfter=14))
    styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], alignment=TA_CENTER, fontSize=12, textColor=colors.HexColor("#7367F0"), leading=18))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#7367F0"), spaceBefore=10, spaceAfter=8))
    styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontSize=8.5, leading=12, textColor=colors.HexColor("#3B4056")))
    story = [Spacer(1, 40 * mm), Paragraph("ShopPulse", styles["CoverTitle"]), Paragraph("E-Commerce Sales and Customer Behaviour Analytics", styles["CoverSub"]), Spacer(1, 12 * mm), Paragraph(f"Report generated: {summary['Report Generated']}", styles["BodySmall"]), Spacer(1, 8 * mm), Paragraph(filter_description, styles["BodySmall"]), PageBreak()]

    story += [Paragraph("Executive Summary", styles["Section"])]
    kpi_data = [["Metric", "Value"], ["Total Revenue", _fmt(summary["Total Revenue"], True)], ["Total Orders", _fmt(summary["Total Orders"])], ["Total Customers", _fmt(summary["Total Customers"])], ["Average Order Value", _fmt(summary["Average Order Value"], True)]]
    story += [_make_table(kpi_data), Spacer(1, 7 * mm)]

    section_order = [("Sales Performance", ["Sales Summary"]), ("Product Analytics", ["Product Performance", "Category Performance"]), ("Customer Analytics", ["Customer Performance", "RFM Analysis"])]
    for title, names in section_order:
        available = [(name, tables[name]) for name in names if name in tables and not tables[name].empty]
        if not available:
            continue
        story.append(Paragraph(title, styles["Section"]))
        for name, table in available:
            display_table = table
            if name == "Customer Performance" and "Customer ID" in table.columns:
                preferred = ["Customer ID", "Unique Orders", "Total Spending", "Average Order Value", "Last Purchase Date", "RFM Category"]
                display_table = table[[column for column in preferred if column in table.columns]]
            story += [_dataframe_table(display_table), Spacer(1, 4 * mm)]

    if insights:
        story.append(Paragraph("Business Insights", styles["Section"]))
        for insight in insights:
            text = f"<b>{insight['category']} - {insight['title']}</b><br/>{insight['finding']} {insight['explanation']}"
            if insight.get("recommendation"):
                text += f"<br/><b>Recommendation:</b> {insight['recommendation']}"
            story += [Paragraph(text, styles["BodySmall"]), Spacer(1, 3 * mm)]

    story.append(Paragraph("Methodology and Limitations", styles["Section"]))
    methodology = "Revenue uses the mapped revenue field when available; otherwise it is derived from valid quantity and unit price values with only understood discount formats applied. Orders and category order counts use unique Order IDs. Customer metrics use unique Customer IDs. Missing or ambiguous fields are omitted rather than estimated. Insights are descriptive and do not establish causation or profitability without cost data."
    story.append(Paragraph(methodology, styles["BodySmall"]))
    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return output.getvalue()


def _make_table(data: list[list[object]]) -> object:
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle
    table = Table(data, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7367F0")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#EAE8F1")), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F7FA")]), ("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
    return table


def _dataframe_table(frame: pd.DataFrame) -> object:
    data = [[str(column) for column in frame.columns]]
    for row in _clean_table(frame).head(30).itertuples(index=False, name=None):
        data.append([str(value)[:80] for value in row])
    return _make_table(data)


def _footer(canvas, document) -> None:
    from reportlab.lib.units import mm

    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColorRGB(0.55, 0.54, 0.60)
    canvas.drawString(16 * mm, 9 * mm, "ShopPulse - Local analytics report")
    canvas.drawRightString(194 * mm, 9 * mm, f"Page {document.page}")
    canvas.restoreState()
