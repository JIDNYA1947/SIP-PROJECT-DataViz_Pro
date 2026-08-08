"""KPI computation utility."""
import numpy as np
from .anomaly import data_quality_score


def compute_kpis(df, profile, cleaning_steps_count=0):
    numeric_cols = profile["numeric_cols"]
    rows = max(profile["rows"], 1)

    if numeric_cols:
        primary = numeric_cols[0]
        avg_val = round(float(df[primary].mean()), 2)
        max_val = round(float(df[primary].max()), 2)
        min_val = round(float(df[primary].min()), 2)
        series = df[primary].dropna()
        if len(series) > 1:
            growth = round(((series.iloc[-1] - series.iloc[0]) / abs(series.iloc[0])) * 100, 2) if series.iloc[0] != 0 else 0.0
        else:
            growth = 0.0
    else:
        avg_val = max_val = min_val = growth = 0.0
        primary = None

    completion = round(100 - profile["missing_pct"], 2)
    quality = data_quality_score(df, profile)
    freshness = "Live" if profile["date_cols"] else "N/A"

    kpis = {
        "primary_column": primary,
        "dataset_health": quality,
        "data_quality": quality,
        "average": avg_val,
        "maximum": max_val,
        "minimum": min_val,
        "growth": growth,
        "completion": completion,
        "freshness": freshness,
        "total_records": profile["rows"],
        "processed_records": profile["rows"] - profile["duplicate_rows"],
        "cleaning_score": min(100, quality + cleaning_steps_count * 2),
    }
    return kpis
