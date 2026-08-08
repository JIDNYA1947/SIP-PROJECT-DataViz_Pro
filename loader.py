"""Data loading and dataset profiling utilities."""
import os
import pandas as pd
import numpy as np


def load_file(filepath):
    """Load a CSV or Excel file into a pandas DataFrame."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(filepath)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(filepath)
    else:
        raise ValueError("Unsupported file type: " + ext)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _try_parse_dates(df):
    """Best-effort detection of date-like object columns."""
    date_cols = []
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna().astype(str).head(20)
            if len(sample) == 0:
                continue
            try:
                parsed = pd.to_datetime(sample, errors="coerce", format=None)
                if parsed.notna().mean() > 0.8:
                    date_cols.append(col)
            except Exception:
                continue
    return date_cols


def classify_columns(df):
    """Classify columns into numeric, categorical, date, boolean, text."""
    numeric_cols = list(df.select_dtypes(include=[np.number]).columns)
    bool_cols = list(df.select_dtypes(include=["bool"]).columns)
    existing_date_cols = list(df.select_dtypes(include=["datetime64[ns]", "datetime64"]).columns)
    detected_date_cols = _try_parse_dates(df)
    date_cols = list(dict.fromkeys(existing_date_cols + detected_date_cols))

    remaining = [c for c in df.columns if c not in numeric_cols + bool_cols + date_cols]
    categorical_cols, text_cols = [], []
    for col in remaining:
        nunique = df[col].nunique(dropna=True)
        n = max(len(df), 1)
        if df[col].dtype == object and nunique / n < 0.5:
            categorical_cols.append(col)
        else:
            text_cols.append(col)
    return {
        "numeric": numeric_cols,
        "categorical": categorical_cols,
        "date": date_cols,
        "boolean": bool_cols,
        "text": text_cols,
    }


def profile_dataframe(df, filepath=None):
    """Build a full profile dict describing the dataset."""
    cols = classify_columns(df)
    missing_total = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    memory_bytes = int(df.memory_usage(deep=True).sum())

    file_size_bytes = os.path.getsize(filepath) if filepath and os.path.exists(filepath) else memory_bytes

    unique_values = {c: int(df[c].nunique(dropna=True)) for c in df.columns}

    profile = {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "missing_values": missing_total,
        "missing_pct": round(missing_total / (len(df) * max(len(df.columns), 1)) * 100, 2) if len(df) else 0,
        "numeric_cols": cols["numeric"],
        "categorical_cols": cols["categorical"],
        "date_cols": cols["date"],
        "boolean_cols": cols["boolean"],
        "text_cols": cols["text"],
        "n_numeric": len(cols["numeric"]),
        "n_categorical": len(cols["categorical"]),
        "n_date": len(cols["date"]),
        "n_boolean": len(cols["boolean"]),
        "n_text": len(cols["text"]),
        "duplicate_rows": duplicate_rows,
        "file_size_bytes": file_size_bytes,
        "file_size_human": human_size(file_size_bytes),
        "memory_bytes": memory_bytes,
        "memory_human": human_size(memory_bytes),
        "unique_values": unique_values,
        "column_names": list(df.columns),
    }
    return profile


def human_size(num_bytes):
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"
