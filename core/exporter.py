"""
core/exporter.py
Handles export of cleaned data and reports:
- Cleaned CSV
- Cleaned Excel (styled)
- PDF report (ReportLab)
- Excel summary report (multi-sheet)
"""

import os
import io
import json
import pandas as pd
import numpy as np
from typing import Dict, Any
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER


# --------------------------------------------------------------------------
# Palette (matching dark UI theme)
# --------------------------------------------------------------------------
PURPLE = colors.HexColor("#7c3aed")
CYAN   = colors.HexColor("#06b6d4")
DARK   = colors.HexColor("#0d0f14")
LIGHT  = colors.HexColor("#e2e8f0")
GRAY   = colors.HexColor("#334155")
WHITE  = colors.white


class DataExporter:
    def __init__(self, df: pd.DataFrame, report: Dict[str, Any], cleaning_report: Dict[str, Any]):
        self.df = df
        self.report = report
        self.cleaning_report = cleaning_report

    # ------------------------------------------------------------------
    # 1. CSV export
    # ------------------------------------------------------------------
    def to_csv(self, path: str):
        self.df.to_csv(path, index=False)

    # ------------------------------------------------------------------
    # 2. Excel export — styled
    # ------------------------------------------------------------------
    def to_excel_cleaned(self, path: str):
        with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
            self.df.to_excel(writer, sheet_name="Cleaned Data", index=False)
            wb = writer.book
            ws = writer.sheets["Cleaned Data"]

            # Header format
            hdr_fmt = wb.add_format({
                "bold": True, "bg_color": "#7c3aed", "font_color": "#ffffff",
                "border": 1, "border_color": "#4c1d95", "align": "center",
            })
            # Alternate row format
            row_fmt = wb.add_format({"bg_color": "#1e1b4b", "font_color": "#e2e8f0", "border": 1, "border_color": "#312e81"})
            row_alt_fmt = wb.add_format({"bg_color": "#0d0f14", "font_color": "#e2e8f0", "border": 1, "border_color": "#312e81"})

            for col_num, col_name in enumerate(self.df.columns):
                ws.write(0, col_num, col_name, hdr_fmt)
                ws.set_column(col_num, col_num, max(15, len(str(col_name)) + 4))

            for row_num in range(len(self.df)):
                fmt = row_fmt if row_num % 2 == 0 else row_alt_fmt
                for col_num, val in enumerate(self.df.iloc[row_num]):
                    ws.write(row_num + 1, col_num, val if not pd.isna(val) else "", fmt)

    # ------------------------------------------------------------------
    # 3. Excel summary report (multi-sheet)
    # ------------------------------------------------------------------
    def to_excel_summary(self, path: str):
        with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
            wb = writer.book
            hdr_fmt = wb.add_format({"bold": True, "bg_color": "#7c3aed", "font_color": "#ffffff", "border": 1})
            cell_fmt = wb.add_format({"bg_color": "#1e1b4b", "font_color": "#e2e8f0", "border": 1})

            def _write_df(df_to_write: pd.DataFrame, sheet: str):
                df_to_write.to_excel(writer, sheet_name=sheet, index=False)
                ws = writer.sheets[sheet]
                for col_num, col_name in enumerate(df_to_write.columns):
                    ws.write(0, col_num, col_name, hdr_fmt)
                    ws.set_column(col_num, col_num, 20)
                for row_num in range(len(df_to_write)):
                    for col_num, val in enumerate(df_to_write.iloc[row_num]):
                        ws.write(row_num + 1, col_num, str(val) if not (isinstance(val, float) and np.isnan(val)) else "", cell_fmt)

            # Sheet 1 — Overview
            overview = self.report.get("overview", {})
            ov_df = pd.DataFrame([{"Metric": k, "Value": v} for k, v in overview.items() if not isinstance(v, list)])
            _write_df(ov_df, "Overview")

            # Sheet 2 — Missing Analysis
            miss = self.report.get("missing_analysis", [])
            if miss:
                _write_df(pd.DataFrame(miss), "Missing Values")

            # Sheet 3 — Data Types
            dtype_sum = self.report.get("dtype_summary", [])
            if dtype_sum:
                _write_df(pd.DataFrame(dtype_sum), "Data Types")

            # Sheet 4 — Statistical Summary
            stats = self.report.get("statistical_summary", {})
            if stats:
                rows = []
                for col, s in stats.items():
                    row = {"column": col}
                    row.update(s)
                    rows.append(row)
                _write_df(pd.DataFrame(rows), "Statistics")

            # Sheet 5 — Insights
            insights = self.report.get("insights", [])
            if insights:
                _write_df(pd.DataFrame({"Insight": insights}), "Insights")

            # Sheet 6 — Cleaning Log
            steps = self.cleaning_report.get("steps", [])
            if steps:
                _write_df(pd.DataFrame(steps), "Cleaning Log")

    # ------------------------------------------------------------------
    # 4. PDF report
    # ------------------------------------------------------------------
    def to_pdf(self, path: str):
        doc = SimpleDocTemplate(
            path,
            pagesize=A4,
            rightMargin=2 * cm, leftMargin=2 * cm,
            topMargin=2 * cm, bottomMargin=2 * cm,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "CustomTitle", parent=styles["Title"],
            fontSize=22, textColor=PURPLE, spaceAfter=6, alignment=TA_CENTER,
        )
        h1_style = ParagraphStyle(
            "H1", parent=styles["Heading1"],
            fontSize=14, textColor=CYAN, spaceBefore=14, spaceAfter=4,
        )
        h2_style = ParagraphStyle(
            "H2", parent=styles["Heading2"],
            fontSize=11, textColor=PURPLE, spaceBefore=10, spaceAfter=3,
        )
        body_style = ParagraphStyle(
            "Body", parent=styles["Normal"],
            fontSize=9, textColor=colors.HexColor("#374151"), spaceAfter=3,
        )
        insight_style = ParagraphStyle(
            "Insight", parent=styles["Normal"],
            fontSize=9, textColor=colors.HexColor("#1d4ed8"),
            spaceAfter=3, leftIndent=10,
        )

        elements = []
        overview = self.report.get("overview", {})

        # ---- Title ----
        elements.append(Spacer(1, 0.5 * cm))
        elements.append(Paragraph("📊 Data Cleaning & Analysis Report", title_style))
        elements.append(HRFlowable(width="100%", thickness=2, color=PURPLE, spaceAfter=12))

        # ---- Section 1: Overview ----
        elements.append(Paragraph("1. Dataset Overview", h1_style))
        ov_data = [
            ["Metric", "Value"],
            ["Original Rows", overview.get("original_rows", "—")],
            ["Original Columns", overview.get("original_cols", "—")],
            ["Cleaned Rows", overview.get("cleaned_rows", "—")],
            ["Cleaned Columns", overview.get("cleaned_cols", "—")],
            ["Rows Removed", overview.get("rows_removed", "—")],
            ["Memory Usage (KB)", overview.get("memory_usage_kb", "—")],
        ]
        elements.append(self._make_table(ov_data))
        elements.append(Spacer(1, 0.3 * cm))

        # ---- Section 2: Missing Values ----
        elements.append(Paragraph("2. Missing Value Analysis", h1_style))
        miss = self.report.get("missing_analysis", [])
        if miss:
            miss_data = [["Column", "Missing Count", "Missing %", "Present Count"]]
            for m in miss:
                miss_data.append([m["column"], m["missing_count"], f"{m['missing_pct']}%", m["present_count"]])
            elements.append(self._make_table(miss_data))
        elements.append(Spacer(1, 0.3 * cm))

        # ---- Section 3: Data Types ----
        elements.append(Paragraph("3. Data Type Summary", h1_style))
        dtype_sum = self.report.get("dtype_summary", [])
        if dtype_sum:
            dt_data = [["Column", "Type", "Kind", "Unique Values", "Non-Null"]]
            for d in dtype_sum:
                dt_data.append([d["column"], d["dtype"], d["kind"], d["unique_values"], d["non_null"]])
            elements.append(self._make_table(dt_data))
        elements.append(Spacer(1, 0.3 * cm))

        # ---- Section 4: Statistical Summary ----
        elements.append(Paragraph("4. Statistical Summary", h1_style))
        stats = self.report.get("statistical_summary", {})
        if stats:
            stat_keys = ["count", "mean", "std", "min", "25%", "50%", "75%", "max", "skewness"]
            stat_header = ["Column"] + stat_keys
            stat_data = [stat_header]
            for col, s in stats.items():
                row = [col] + [str(s.get(k, "—")) if s.get(k) is not None else "—" for k in stat_keys]
                stat_data.append(row)
            elements.append(self._make_table(stat_data, small=True))
        elements.append(Spacer(1, 0.3 * cm))

        # ---- Section 5: Cleaning Log ----
        elements.append(Paragraph("5. Cleaning Log", h1_style))
        steps = self.cleaning_report.get("steps", [])
        for step in steps:
            elements.append(Paragraph(f"<b>{step['step']}:</b> {step['detail']}", body_style))

        # ---- Section 6: Insights ----
        elements.append(Spacer(1, 0.4 * cm))
        elements.append(Paragraph("6. Key Insights", h1_style))
        for insight in self.report.get("insights", []):
            elements.append(Paragraph(insight, insight_style))

        doc.build(elements)

    # ------------------------------------------------------------------
    # Helper: build styled PDF table
    # ------------------------------------------------------------------
    def _make_table(self, data, small: bool = False):
        font_size = 7 if small else 8
        t = Table(data, repeatRows=1)
        style = TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
            ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), font_size + 1),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), WHITE]),
            ("FONTSIZE", (0, 1), (-1, -1), font_size),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ])
        t.setStyle(style)
        return t
