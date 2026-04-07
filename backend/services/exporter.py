from __future__ import annotations

import io
from datetime import datetime
from typing import Sequence

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    GradientFill,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter

from models import AdCopy, CopyType

# ---- Color palette ----
COLOR_HEADER_BG = "1976D2"       # Material Blue 700
COLOR_HEADER_FG = "FFFFFF"
COLOR_KEY_BG = "E3F2FD"          # Blue 50
COLOR_USP_BG = "E8F5E9"          # Green 50
COLOR_UNKNOWN_BG = "F5F5F5"      # Grey 100
COLOR_BORDER = "BDBDBD"

COLUMNS = [
    ("번호", 6),
    ("사이트", 10),
    ("브랜드", 16),
    ("제품", 20),
    ("카피 유형", 12),
    ("광고 카피", 55),
    ("분류 이유", 40),
    ("온에어 날짜", 14),
    ("원본 URL", 40),
]

FILL_KEY = PatternFill("solid", fgColor=COLOR_KEY_BG)
FILL_USP = PatternFill("solid", fgColor=COLOR_USP_BG)
FILL_UNKNOWN = PatternFill("solid", fgColor=COLOR_UNKNOWN_BG)

THIN_SIDE = Side(style="thin", color=COLOR_BORDER)
THIN_BORDER = Border(
    left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE
)


def export_to_excel(copies: Sequence[AdCopy]) -> bytes:
    """
    Build a styled .xlsx workbook from a list of AdCopy records.
    Returns raw bytes ready to stream as an HTTP response.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "광고 카피 리스트"

    # ---- Header row ----
    header_font = Font(name="맑은 고딕", bold=True, color=COLOR_HEADER_FG, size=11)
    header_fill = PatternFill("solid", fgColor=COLOR_HEADER_BG)
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for col_idx, (col_name, col_width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = THIN_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = col_width

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"

    # ---- Data rows ----
    cell_font = Font(name="맑은 고딕", size=10)
    wrap_align = Alignment(vertical="top", wrap_text=True)
    center_align = Alignment(horizontal="center", vertical="top")

    for row_idx, copy in enumerate(copies, start=2):
        fill = {
            CopyType.KEY: FILL_KEY,
            CopyType.USP: FILL_USP,
            CopyType.UNKNOWN: FILL_UNKNOWN,
        }[copy.copy_type]

        type_label = {
            CopyType.KEY: "Key Copy",
            CopyType.USP: "USP Copy",
            CopyType.UNKNOWN: "미분류",
        }[copy.copy_type]

        site_label = copy.source_site.upper()

        row_data = [
            row_idx - 1,
            site_label,
            copy.brand,
            copy.product,
            type_label,
            copy.copy_text,
            copy.classification_reason,
            copy.aired_date.strftime("%Y.%m.%d") if copy.aired_date else "",
            copy.source_url,
        ]

        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.fill = fill
            cell.font = cell_font
            cell.border = THIN_BORDER
            if col_idx in (1, 2, 5, 8):  # numeric/short cols → center
                cell.alignment = center_align
            else:
                cell.alignment = wrap_align

        ws.row_dimensions[row_idx].height = 48

    # ---- Summary sheet ----
    ws_summary = wb.create_sheet("요약")
    _write_summary(ws_summary, copies)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _write_summary(ws, copies: Sequence[AdCopy]) -> None:
    """Write a brief summary sheet with counts per site and type."""
    ws.title = "요약"

    # Aggregate
    sites = sorted({c.source_site for c in copies})
    rows = []
    for site in sites:
        site_copies = [c for c in copies if c.source_site == site]
        rows.append(
            [
                site.upper(),
                sum(1 for c in site_copies if c.copy_type == CopyType.KEY),
                sum(1 for c in site_copies if c.copy_type == CopyType.USP),
                sum(1 for c in site_copies if c.copy_type == CopyType.UNKNOWN),
                len(site_copies),
            ]
        )

    header_font = Font(name="맑은 고딕", bold=True, color=COLOR_HEADER_FG, size=11)
    header_fill = PatternFill("solid", fgColor=COLOR_HEADER_BG)
    center = Alignment(horizontal="center", vertical="center")

    headers = ["사이트", "Key Copy", "USP Copy", "미분류", "합계"]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center
        ws.column_dimensions[get_column_letter(col_idx)].width = 14

    for row_idx, row in enumerate(rows, start=2):
        for col_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name="맑은 고딕", size=10)
            cell.alignment = center

    # Total row
    total_row = len(rows) + 2
    totals = ["합계"]
    for col in range(1, 5):
        totals.append(sum(r[col] for r in rows))
    for col_idx, val in enumerate(totals, start=1):
        cell = ws.cell(row=total_row, column=col_idx, value=val)
        cell.font = Font(name="맑은 고딕", bold=True, size=10)
        cell.fill = PatternFill("solid", fgColor="FFF9C4")
        cell.alignment = center

    # Generated timestamp
    ws.cell(
        row=total_row + 2,
        column=1,
        value=f"생성일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ).font = Font(name="맑은 고딕", italic=True, size=9, color="757575")
