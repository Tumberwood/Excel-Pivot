from __future__ import annotations
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Any
from fastapi import HTTPException


def _read_excel_sheet_names(path: str) -> list[str]:
    ext = Path(path).suffix.lower()
    if ext == ".csv":
        return ["CSV"]
    try:
        engine = "openpyxl" if ext == ".xlsx" else None
        with pd.ExcelFile(path, engine=engine) as xls:
            return list(xls.sheet_names)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Gagal membaca file Excel: {e}")


def get_sheet_names(path: str) -> list[str]:
    return _read_excel_sheet_names(path)


def _detect_header_row(raw: pd.DataFrame) -> int:
    # Heuristic: choose first row within first 10 that looks like a header.
    # Score = number of non-empty string-like unique cells.
    best_idx = 0
    best_score = -1
    limit = min(len(raw), 10)
    for i in range(limit):
        row = raw.iloc[i]
        vals = [v for v in row.tolist() if pd.notna(v) and str(v).strip() != ""]
        if not vals:
            continue
        str_count = sum(1 for v in vals if isinstance(v, str) and not str(v).replace('.', '', 1).replace('-', '', 1).isdigit())
        uniq = len(set(str(v).strip() for v in vals))
        score = str_count * 2 + uniq
        # penalize if next row looks same type-ish (weak)
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx


def read_dataframe(path: str, sheet_name: str | None = None, header_row: int | None = None) -> pd.DataFrame:
    ext = Path(path).suffix.lower()
    try:
        if ext == ".csv":
            # sniff separator/encoding lightly
            try:
                df = pd.read_csv(path, sep=None, engine="python", dtype_backend="numpy_nullable")
            except Exception:
                df = pd.read_csv(path, dtype_backend="numpy_nullable")
        elif ext in {".xlsx", ".xls"}:
            engine = "openpyxl" if ext == ".xlsx" else None
            if sheet_name is None:
                sheet_name = 0
            if header_row is None:
                raw = pd.read_excel(path, sheet_name=sheet_name, header=None, engine=engine, dtype_backend="numpy_nullable")
                header_row = _detect_header_row(raw)
            df = pd.read_excel(path, sheet_name=sheet_name, header=header_row, engine=engine, dtype_backend="numpy_nullable")
        else:
            raise HTTPException(status_code=400, detail="Format file tidak didukung")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Gagal membaca data: {e}")

    # Normalize columns
    df.columns = [str(c).strip() if str(c).strip() and not str(c).lower().startswith("unnamed") else f"Column_{i+1}" for i, c in enumerate(df.columns)]
    # drop fully empty rows/cols
    df = df.dropna(how="all").dropna(axis=1, how="all")
    # ensure unique column names
    seen: dict[str, int] = {}
    new_cols = []
    for c in df.columns:
        if c in seen:
            seen[c] += 1
            new_cols.append(f"{c}_{seen[c]}")
        else:
            seen[c] = 0
            new_cols.append(c)
    df.columns = new_cols
    return df


def infer_kind(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    # try parse dates on object
    if series.dtype == object:
        sample = series.dropna().astype(str).head(20)
        if len(sample) > 0:
            parsed = pd.to_datetime(sample, errors="coerce", dayfirst=True)
            if parsed.notna().sum() >= max(3, int(len(sample) * 0.7)):
                return "date"
        # numeric-like strings
        num = pd.to_numeric(sample, errors="coerce")
        if len(sample) > 0 and num.notna().sum() >= max(3, int(len(sample) * 0.8)):
            return "numeric"
        return "text"
    return "unknown"


def build_column_metadata(df: pd.DataFrame) -> list[dict[str, Any]]:
    meta = []
    for col in df.columns:
        s = df[col]
        kind = infer_kind(s)
        non_null = int(s.notna().sum())
        nulls = int(s.isna().sum())
        sample_vals = []
        for v in s.dropna().head(3).tolist():
            if isinstance(v, (pd.Timestamp, )):
                sample_vals.append(v.strftime("%Y-%m-%d"))
            elif isinstance(v, (np.integer,)):
                sample_vals.append(int(v))
            elif isinstance(v, (np.floating,)):
                fv = float(v)
                sample_vals.append(int(fv) if fv.is_integer() else round(fv, 4))
            else:
                sample_vals.append(str(v)[:60])
        meta.append({
            "name": col,
            "dtype": str(s.dtype),
            "kind": kind,
            "non_null": non_null,
            "nulls": nulls,
            "sample": sample_vals,
        })
    return meta


def dataframe_preview(df: pd.DataFrame, page: int = 1, page_size: int = 50) -> dict[str, Any]:
    page = max(1, page)
    page_size = max(1, min(page_size, 200))
    start = (page - 1) * page_size
    end = start + page_size
    chunk = df.iloc[start:end].copy()
    # make JSON-safe
    chunk = chunk.where(pd.notna(chunk), None)
    rows = []
    for _, row in chunk.iterrows():
        rec = {}
        for k, v in row.items():
            if isinstance(v, pd.Timestamp):
                rec[k] = v.isoformat()
            elif isinstance(v, (np.integer,)):
                rec[k] = int(v)
            elif isinstance(v, (np.floating,)):
                fv = float(v)
                rec[k] = None if np.isnan(fv) else (int(fv) if fv.is_integer() else fv)
            elif isinstance(v, (np.bool_,)):
                rec[k] = bool(v)
            else:
                rec[k] = v
        rows.append(rec)
    return {"rows": rows, "total_rows": int(len(df)), "page": page, "page_size": page_size}



