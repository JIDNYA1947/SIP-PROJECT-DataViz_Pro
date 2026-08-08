"""Statistical computations for numeric columns."""
import numpy as np
import pandas as pd


def compute_statistics(df):
    """Return per-column descriptive statistics for numeric columns."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    stats = {}
    n = max(len(df), 1)
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        mode_vals = series.mode()
        stats[col] = {
            "mean": round(float(series.mean()), 4),
            "median": round(float(series.median()), 4),
            "mode": round(float(mode_vals.iloc[0]), 4) if len(mode_vals) else None,
            "std": round(float(series.std()), 4) if len(series) > 1 else 0.0,
            "variance": round(float(series.var()), 4) if len(series) > 1 else 0.0,
            "q1": round(float(series.quantile(0.25)), 4),
            "q3": round(float(series.quantile(0.75)), 4),
            "p10": round(float(series.quantile(0.10)), 4),
            "p90": round(float(series.quantile(0.90)), 4),
            "p95": round(float(series.quantile(0.95)), 4),
            "min": round(float(series.min()), 4),
            "max": round(float(series.max()), 4),
            "range": round(float(series.max() - series.min()), 4),
            "skewness": round(float(series.skew()), 4) if len(series) > 2 else 0.0,
            "kurtosis": round(float(series.kurt()), 4) if len(series) > 2 else 0.0,
            "missing_pct": round(float(df[col].isna().mean() * 100), 2),
            "unique_pct": round(float(df[col].nunique(dropna=True) / n * 100), 2),
        }
    return stats


def correlation_matrix(df):
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) < 2:
        return None
    return df[numeric_cols].corr(numeric_only=True).round(3)


def covariance_matrix(df):
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) < 2:
        return None
    return df[numeric_cols].cov(numeric_only=True).round(3)
