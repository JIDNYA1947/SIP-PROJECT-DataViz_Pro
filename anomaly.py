"""Anomaly detection, smart insights and alert generation."""
import numpy as np
import pandas as pd


def detect_outliers_iqr(df, numeric_cols):
    """Return dict of column -> outlier count using the IQR method."""
    outliers = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 4:
            outliers[col] = 0
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            outliers[col] = 0
            continue
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers[col] = int(((series < lower) | (series > upper)).sum())
    return outliers


def total_outliers(df, numeric_cols):
    return sum(detect_outliers_iqr(df, numeric_cols).values())


def data_quality_score(df, profile):
    """Compute a 0-100 data quality score."""
    rows = max(profile["rows"], 1)
    total_cells = max(rows * max(profile["columns"], 1), 1)

    missing_penalty = min(40, (profile["missing_values"] / total_cells) * 100 * 0.6)
    dup_penalty = min(25, (profile["duplicate_rows"] / rows) * 100 * 0.5)

    outliers = total_outliers(df, profile["numeric_cols"])
    numeric_cells = rows * max(len(profile["numeric_cols"]), 1)
    outlier_penalty = min(20, (outliers / max(numeric_cells, 1)) * 100 * 0.5)

    constant_cols = sum(1 for c in df.columns if df[c].nunique(dropna=True) <= 1)
    constant_penalty = min(15, constant_cols * 3)

    score = 100 - missing_penalty - dup_penalty - outlier_penalty - constant_penalty
    return int(max(0, min(100, round(score))))


def generate_insights(df, profile):
    """Generate a list of human-readable smart insights."""
    insights = []
    rows = max(profile["rows"], 1)

    if profile["missing_pct"] > 5:
        insights.append(f"High missing values detected: {profile['missing_pct']}% of all cells are empty.")

    if profile["duplicate_rows"] > 0:
        pct = round(profile["duplicate_rows"] / rows * 100, 1)
        insights.append(f"{profile['duplicate_rows']} duplicate rows found ({pct}% of dataset).")

    outliers = detect_outliers_iqr(df, profile["numeric_cols"])
    total_out = sum(outliers.values())
    if total_out > 0:
        worst_col = max(outliers, key=outliers.get) if outliers else None
        insights.append(f"{total_out} outliers detected across numeric columns" + (f", most in '{worst_col}'." if worst_col else "."))

    constant_cols = [c for c in df.columns if df[c].nunique(dropna=True) <= 1]
    if constant_cols:
        insights.append(f"Constant columns with no variation: {', '.join(constant_cols[:5])}.")

    if len(profile["numeric_cols"]) >= 2:
        corr = df[profile["numeric_cols"]].corr(numeric_only=True).abs()
        pairs = []
        for i, c1 in enumerate(corr.columns):
            for c2 in corr.columns[i + 1:]:
                val = corr.loc[c1, c2]
                if pd.notna(val) and val > 0.8:
                    pairs.append(f"{c1} & {c2} ({val:.2f})")
        if pairs:
            insights.append("Highly correlated columns: " + ", ".join(pairs[:3]) + ".")

    for col in profile["categorical_cols"][:5]:
        vc = df[col].value_counts(normalize=True, dropna=True)
        if len(vc) and vc.iloc[0] > 0.6:
            insights.append(f"'{col}' is dominated by '{vc.index[0]}' ({vc.iloc[0]*100:.1f}% of rows).")

    for col in profile["date_cols"]:
        try:
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().any():
                insights.append(f"'{col}' date range: {parsed.min().date()} to {parsed.max().date()}.")
                if parsed.isna().sum() > 0:
                    insights.append(f"'{col}' contains {int(parsed.isna().sum())} invalid or unparseable dates.")
        except Exception:
            pass

    for col in profile["numeric_cols"][:5]:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        insights.append(f"'{col}': largest value {series.max():,.2f}, smallest value {series.min():,.2f}.")
        neg = int((series < 0).sum())
        if neg > 0:
            insights.append(f"'{col}' contains {neg} negative values.")

    if profile["memory_bytes"] > 50 * 1024 * 1024:
        insights.append(f"Dataset uses {profile['memory_human']} of memory — consider optimizing data types.")

    if not insights:
        insights.append("No major data quality issues detected. Dataset looks clean!")

    return insights


def generate_alerts(df, profile):
    """Generate structured alerts with severity levels."""
    alerts = []
    rows = max(profile["rows"], 1)

    if profile["missing_pct"] > 10:
        alerts.append({"title": "High Missing Values", "message": f"{profile['missing_pct']}% of cells are missing.", "severity": "high"})
    elif profile["missing_pct"] > 0:
        alerts.append({"title": "Missing Values", "message": f"{profile['missing_pct']}% of cells are missing.", "severity": "medium"})

    if profile["duplicate_rows"] > 0:
        sev = "high" if profile["duplicate_rows"] / rows > 0.1 else "medium"
        alerts.append({"title": "Duplicate Rows", "message": f"{profile['duplicate_rows']} duplicate rows found.", "severity": sev})

    outliers = detect_outliers_iqr(df, profile["numeric_cols"])
    total_out = sum(outliers.values())
    if total_out > 0:
        alerts.append({"title": "Outliers Detected", "message": f"{total_out} outlier values found in numeric columns.", "severity": "medium"})

    if len(profile["numeric_cols"]) >= 2:
        corr = df[profile["numeric_cols"]].corr(numeric_only=True).abs()
        high_corr = False
        for i, c1 in enumerate(corr.columns):
            for c2 in corr.columns[i + 1:]:
                if pd.notna(corr.loc[c1, c2]) and corr.loc[c1, c2] > 0.85:
                    high_corr = True
        if high_corr:
            alerts.append({"title": "High Correlation", "message": "Some numeric columns are strongly correlated (r > 0.85).", "severity": "low"})

    for col in profile["date_cols"]:
        try:
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.isna().sum() > 0:
                alerts.append({"title": "Invalid Dates", "message": f"'{col}' has {int(parsed.isna().sum())} invalid dates.", "severity": "medium"})
        except Exception:
            pass

    for col in profile["numeric_cols"]:
        neg = int((df[col].dropna() < 0).sum())
        if neg > 0:
            alerts.append({"title": "Negative Values", "message": f"'{col}' contains {neg} negative values.", "severity": "low"})

    if profile["file_size_bytes"] > 20 * 1024 * 1024:
        alerts.append({"title": "Large File Size", "message": f"File size is {profile['file_size_human']}.", "severity": "medium"})

    if profile["memory_bytes"] > 50 * 1024 * 1024:
        alerts.append({"title": "Memory Warning", "message": f"Dataset uses {profile['memory_human']} of memory.", "severity": "high"})

    return alerts
