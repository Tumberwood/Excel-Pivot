from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Any
from fastapi import HTTPException


AGG_MAP = {
    "sum": "sum",
    "mean": "mean",
    "count": "count",
    "nunique": "nunique",
    "min": "min",
    "max": "max",
}

AGG_LABEL = {
    "sum": "Sum",
    "mean": "Avg",
    "count": "Count",
    "nunique": "Count Distinct",
    "min": "Min",
    "max": "Max",
}


def _coerce_filter_value(series: pd.Series, value: Any) -> Any:
    if isinstance(value, list):
        return [_coerce_filter_value(series, v) for v in value]
    if pd.api.types.is_numeric_dtype(series):
        try:
            if value is None or value == "":
                return None
            n = float(value)
            return int(n) if n.is_integer() else n
        except Exception:
            return value
    return value


def apply_filters(df: pd.DataFrame, filters: list[dict]) -> pd.DataFrame:
    if not filters:
        return df
    mask = pd.Series([True] * len(df), index=df.index)
    for f in filters:
        field = f.get("field")
        op = f.get("op", "eq")
        value = f.get("value")
        if not field or field not in df.columns:
            continue
        s = df[field]
        v = _coerce_filter_value(s, value)
        if op == "eq":
            cond = s == v
        elif op == "neq":
            cond = s != v
        elif op == "contains":
            cond = s.astype(str).str.contains(str(value), case=False, na=False)
        elif op == "gt":
            cond = pd.to_numeric(s, errors="coerce") > float(v)
        elif op == "gte":
            cond = pd.to_numeric(s, errors="coerce") >= float(v)
        elif op == "lt":
            cond = pd.to_numeric(s, errors="coerce") < float(v)
        elif op == "lte":
            cond = pd.to_numeric(s, errors="coerce") <= float(v)
        elif op == "in":
            vals = v if isinstance(v, list) else [v]
            cond = s.isin(vals)
        elif op == "not_in":
            vals = v if isinstance(v, list) else [v]
            cond = ~s.isin(vals)
        else:
            cond = pd.Series([True] * len(df), index=df.index)
        mask &= cond.fillna(False)
    return df[mask]


def compute_pivot(df: pd.DataFrame, config: dict, options: dict) -> dict[str, Any]:
    rows = [r for r in config.get("rows", []) if r in df.columns]
    cols = [c for c in config.get("columns", []) if c in df.columns]
    values = config.get("values", [])
    filters = config.get("filters", [])

    if not values:
        raise HTTPException(status_code=400, detail="Pilih minimal 1 field pada Values")
    if not rows and not cols:
        raise HTTPException(status_code=400, detail="Pilih minimal 1 field pada Rows atau Columns")

    # validate values
    clean_values = []
    for v in values:
        field = v.get("field")
        agg = v.get("agg", "sum")
        if not field or field not in df.columns:
            continue
        if agg not in AGG_MAP:
            agg = "sum"
        label = v.get("label") or f"{AGG_LABEL.get(agg, agg)} of {field}"
        clean_values.append({"field": field, "agg": agg, "label": label})
    if not clean_values:
        raise HTTPException(status_code=400, detail="Field Values tidak valid")

    work = apply_filters(df, filters).copy()
    if len(work) == 0:
        return {"columns": rows + cols + [v["label"] for v in clean_values], "rows": [], "total_rows": 0, "grand_total": None, "meta": {"filtered_rows": 0}}

    # Avoid conflict when a value field is also used as row/column dimension
    dim_fields = set(rows + cols)
    value_cols = []
    aggfunc = {}
    for v in clean_values:
        src = v["field"]
        use_col = src
        if src in dim_fields:
            use_col = f"__val__{src}__{v['agg']}__{len(value_cols)}"
            work[use_col] = work[src]
        if v["agg"] in {"sum", "mean", "min", "max"}:
            work[use_col] = pd.to_numeric(work[use_col], errors="coerce")
        v["_use_col"] = use_col
        value_cols.append(use_col)
        aggfunc.setdefault(use_col, [])
        if v["agg"] not in aggfunc[use_col]:
            aggfunc[use_col].append(v["agg"])

    # For single value+agg use simple aggfunc form
    if len(clean_values) == 1:
        agg_arg = clean_values[0]["agg"]
    else:
        agg_arg = {v["_use_col"]: v["agg"] for v in clean_values}

    try:
        pivot = pd.pivot_table(
            work,
            index=rows if rows else None,
            columns=cols if cols else None,
            values=value_cols,
            aggfunc=agg_arg,
            fill_value=0,
            dropna=False,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Gagal menghitung pivot: {e}")

    # Flatten columns into a clean DataFrame
    if cols:
        flat = pivot.copy()
        flat.columns = [
            " | ".join([str(x) for x in (col if isinstance(col, tuple) else (col,)) if str(x) != ""])
            for col in flat.columns
        ]
        flat = flat.reset_index()
        # Rename value columns to friendly names
        rename_map = {}
        for col in flat.columns:
            if col in rows:
                continue
            new_name = str(col)
            for v in clean_values:
                src = v.get("_use_col", v["field"])
                new_name = new_name.replace(f"{src} | {v['agg']}", v["label"])
                new_name = new_name.replace(f"{v['agg']} | {src}", v["label"])
                new_name = new_name.replace(f"{v['field']} | {v['agg']}", v["label"])
                new_name = new_name.replace(f"{v['agg']} | {v['field']}", v["label"])
                # when single value and columns split gives (use_col, colVal)
                if len(clean_values) == 1 and new_name.startswith(src + " | "):
                    suffix = new_name[len(src) + 3:]
                    new_name = f"{v['label']} | {suffix}"
                if len(clean_values) == 1 and new_name.startswith(v["field"] + " | "):
                    suffix = new_name[len(v["field"]) + 3:]
                    new_name = f"{v['label']} | {suffix}"
                # single value, no explicit agg in name
                if len(clean_values) == 1 and new_name in (src, v["field"]):
                    new_name = v["label"]
            rename_map[col] = new_name
        flat = flat.rename(columns=rename_map)
    else:
        flat = pivot.reset_index()
        new_cols = []
        for c in flat.columns:
            if isinstance(c, tuple):
                parts = [str(x) for x in c if x is not None and str(x) != ""]
                label = None
                if len(parts) == 2:
                    a, b = parts
                    for v in clean_values:
                        src = v.get("_use_col", v["field"])
                        if (a == src and b == v["agg"]) or (b == src and a == v["agg"]) or (a == v["field"] and b == v["agg"]) or (b == v["field"] and a == v["agg"]):
                            label = v["label"]
                            break
                    if not label:
                        if b in AGG_MAP:
                            label = f"{AGG_LABEL.get(b,b)} of {a}"
                        else:
                            label = " | ".join(parts)
                else:
                    label = " | ".join(parts) if parts else "value"
                new_cols.append(label)
            else:
                new_cols.append(str(c))
        flat.columns = new_cols
        # If single value ended up named as field/agg, map to label
        if len(clean_values) == 1:
            v = clean_values[0]
            src = v.get("_use_col", v["field"])
            flat = flat.rename(columns={v["field"]: v["label"], src: v["label"], f"{v['agg']}": v["label"]})

    # Subtotals (simple): for multi-row grouping, add subtotal rows per top-level group
    show_subtotals = options.get("show_subtotals", False)
    if show_subtotals and len(rows) >= 2:
        flat = _add_subtotals(flat, rows)

    # Grand total (computed on the final numeric columns)
    grand_total = None
    show_grand = options.get("show_grand_total", True)
    if show_grand:
        gt = {}
        for col in flat.columns:
            if col in rows:
                continue
            if pd.api.types.is_numeric_dtype(flat[col]):
                total = float(pd.to_numeric(flat[col], errors="coerce").sum())
                gt[col] = int(total) if float(total).is_integer() else round(total, 4)
        if gt:
            grand_total = gt

    # Sorting
    sort_by = options.get("sort_by")
    sort_dir = options.get("sort_dir", "asc")
    if sort_by and sort_by in flat.columns:
        flat = flat.sort_values(by=sort_by, ascending=(sort_dir == "asc"), kind="mergesort")

    # limit
    limit = options.get("limit") or 500
    limit = max(1, min(int(limit), 5000))
    limited = flat.head(limit).copy()

    # JSON-safe rows
    def _safe_val(v):
        # pandas NA / NaN
        try:
            if v is pd.NA:
                return None
        except Exception:
            pass
        if v is None:
            return None
        if isinstance(v, float) and np.isnan(v):
            return None
        if isinstance(v, pd.Timestamp):
            return v.strftime("%Y-%m-%d")
        if isinstance(v, (np.integer,)):
            return int(v)
        if isinstance(v, (np.floating,)):
            fv = float(v)
            if np.isnan(fv):
                return None
            return int(fv) if fv.is_integer() else round(fv, 6)
        if isinstance(v, (np.bool_,)):
            return bool(v)
        # catch pandas NAType that slipped through
        if type(v).__name__ == "NAType":
            return None
        return v

    limited = limited.where(pd.notna(limited), None)
    out_rows = []
    for _, row in limited.iterrows():
        rec = {}
        for k, v in row.items():
            rec[str(k)] = _safe_val(v)
        out_rows.append(rec)

    if grand_total:
        grand_total = {str(k): _safe_val(v) for k, v in grand_total.items()}

    columns_out = [str(c) for c in limited.columns]
    meta = {
        "source_rows": int(len(df)),
        "filtered_rows": int(len(work)),
        "result_rows": int(len(flat)),
        "truncated": len(flat) > limit,
        "rows_fields": rows,
        "columns_fields": cols,
        "value_fields": [
            {"field": v.get("field"), "agg": v.get("agg"), "label": v.get("label")}
            for v in clean_values
        ],
    }
    return {
        "columns": columns_out,
        "rows": out_rows,
        "total_rows": int(len(flat)),
        "grand_total": grand_total,
        "meta": meta,
    }


def _add_subtotals(df: pd.DataFrame, rows: list[str]) -> pd.DataFrame:
    # Subtotal by the first row grouping level only (keeps it simple & predictable)
    group_col = rows[0]
    if group_col not in df.columns:
        return df
    numeric_cols = [c for c in df.columns if c not in rows and pd.api.types.is_numeric_dtype(df[c])]
    if not numeric_cols:
        return df
    out = []
    for key, grp in df.groupby(group_col, dropna=False, sort=False):
        out.append(grp)
        subtotal = {c: None for c in df.columns}
        subtotal[group_col] = f"{key} (Subtotal)"
        for c in numeric_cols:
            subtotal[c] = grp[c].sum()
        out.append(pd.DataFrame([subtotal]))
    return pd.concat(out, ignore_index=True)






