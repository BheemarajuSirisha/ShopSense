import io
from typing import Optional
import pandas as pd
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_pdf_report(
    title: str,
    df: pd.DataFrame,
    subtitle: Optional[str] = None,
    max_rows: int = 50
) -> bytes:
    """
    Generates an executive analytical PDF report for any filtered DataFrame or table view
    using ReportLab, returning binary PDF bytes ready for streaming or downloading.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name="DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0F766E")
    )
    subtitle_style = ParagraphStyle(
        name="DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#475569")
    )
    cell_style = ParagraphStyle(
        name="CellText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#0F172A")
    )
    header_style = ParagraphStyle(
        name="HeaderCellText",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.white
    )

    story = [
        Paragraph(title, title_style),
        Spacer(1, 6),
    ]

    if subtitle:
        story.append(Paragraph(subtitle, subtitle_style))
        story.append(Spacer(1, 10))
    else:
        story.append(Spacer(1, 10))

    # Format table data
    if df is not None and not df.empty:
        df_preview = df.head(max_rows).copy()
        
        # Limit columns to max 10 for layout readability
        if len(df_preview.columns) > 10:
            df_preview = df_preview.iloc[:, :10]

        headers = [Paragraph(str(col), header_style) for col in df_preview.columns]
        table_data = [headers]

        for _, row in df_preview.iterrows():
            formatted_row = []
            for val in row:
                if isinstance(val, float):
                    val_str = f"{val:,.2f}"
                elif isinstance(val, int):
                    val_str = f"{val:,}"
                else:
                    val_str = str(val)[:40]
                formatted_row.append(Paragraph(val_str, cell_style))
            table_data.append(formatted_row)

        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No records found for the selected view.", cell_style))

    doc.build(story)
    return buffer.getvalue()

