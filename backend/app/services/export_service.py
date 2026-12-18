from __future__ import annotations
from pathlib import Path
from typing import Any
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows


def _style_header(ws, row_idx: int = 1):
    fill = PatternFill("solid", fgColor="1D4ED8")  # blue-700
    font = Font(color="FFFFFF", bold=True)
    align = Alignment(vertical="center")
    for cell in ws[row_idx]:
        cell.fill = fill
        cell.font = font
        cell.alignment = align


def _autosize(ws, min_w: int = 10, max_w: int = 42):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col[:200]:  # sample
            val = cell.value
            if val is None:
                continue
            max_len = max(max_len, len(str(val)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, min_w), max_w)


def _apply_number_formats(ws, df: pd.DataFrame, header_row: int = 1):
    # apply basic number formats based on dtype
    for idx, col_name in enumerate(df.columns, start=1):
        series = df[col_name]
        if pd.api.types.is_integer_dtype(series):
            fmt = '#,##0'
        elif pd.api.types.is_float_dtype(series):
            fmt = '#,##0.00'
        elif pd.api.types.is_datetime64_any_dtype(series):
            fmt = 'yyyy-mm-dd'
        else:
            continue
        col_letter = get_column_letter(idx)
        for row in ws.iter_rows(min_row=header_row + 1, min_col=idx, max_col=idx, max_row=ws.max_row):
            for cell in row:
                if isinstance(cell.value, (int, float)):
                    cell.number_format = fmt


def _excel_safe(v):
    """Convert pandas nullable values (pd.NA/NaT/NaN) into None for openpyxl."""
    if v is None:
        return None
    if str(type(v).__name__) == "NAType":
        return None
    if v is pd.NaT:
        return None
    try:
        if v is pd.NA:
            return None
    except Exception:
        pass
    if isinstance(v, float) and pd.isna(v):
        return None
    return v


def _write_df_sheet(wb: Workbook, title: str, df: pd.DataFrame):
    ws = wb.create_sheet(title=title[:31])
    for r in dataframe_to_rows(df, index=False, header=True):
        ws.append([_excel_safe(v) for v in r])
    if ws.max_row >= 1:
        _style_header(ws, 1)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        _apply_number_formats(ws, df, header_row=1)
        _autosize(ws)
    return ws


def export_pivot_excel(
    output_path: str,
    source_df: pd.DataFrame,
    pivot_columns: list[str],
    pivot_rows: list[dict[str, Any]],
    meta: dict[str, Any],
    report_name: str = "Pivot Report",
) -> str:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    # remove default
    wb.remove(wb.active)

    # Pivot sheet
    pivot_df = pd.DataFrame(pivot_rows, columns=pivot_columns)
    ws_pivot = _write_df_sheet(wb, "Pivot Result", pivot_df)

    # Add grand total row if numeric columns exist
    numeric_cols = [c for c in pivot_df.columns if pd.api.types.is_numeric_dtype(pivot_df[c])]
    if not pivot_df.empty and numeric_cols:
        total_row_idx = ws_pivot.max_row + 1
        ws_pivot.cell(row=total_row_idx, column=1, value="Grand Total").font = Font(bold=True)
        for idx, col in enumerate(pivot_df.columns, start=1):
            if col in numeric_cols:
                col_letter = get_column_letter(idx)
                # sum from row 2 to last data row
                cell = ws_pivot.cell(row=total_row_idx, column=idx)
                cell.value = f"=SUBTOTAL(9,{col_letter}2:{col_letter}{total_row_idx-1})"
                cell.font = Font(bold=True)
                cell.number_format = '#,##0.00'
                cell.fill = PatternFill("solid", fgColor="DBEAFE")
        # style label cell
        ws_pivot.cell(row=total_row_idx, column=1).fill = PatternFill("solid", fgColor="DBEAFE")

    # Metadata sheet
    meta_rows = [
        {"Field": "Report Name", "Value": report_name},
        {"Field": "Source Rows", "Value": meta.get("source_rows")},
        {"Field": "Filtered Rows", "Value": meta.get("filtered_rows")},
        {"Field": "Result Rows", "Value": meta.get("result_rows")},
        {"Field": "Rows", "Value": ", ".join(meta.get("rows_fields", []))},
        {"Field": "Columns", "Value": ", ".join(meta.get("columns_fields", []))},
        {"Field": "Values", "Value": ", ".join([v.get("label", "") for v in meta.get("value_fields", [])])},
    ]
    meta_df = pd.DataFrame(meta_rows)
    _write_df_sheet(wb, "Report Info", meta_df)

    # Source sheet (limit to avoid massive files)
    src = source_df.copy()
    max_rows = 50000
    if len(src) > max_rows:
        src = src.head(max_rows)
    # make datetimes friendly
    for c in src.columns:
        if pd.api.types.is_datetime64_any_dtype(src[c]):
            src[c] = src[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    _write_df_sheet(wb, "Source Data", src)

    wb.properties.title = report_name
    wb.save(output_path)
    return output_path

