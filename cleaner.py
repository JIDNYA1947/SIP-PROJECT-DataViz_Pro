"""Data cleaning operations. Each function accepts a DataFrame and returns a new cleaned DataFrame."""
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder


def remove_missing(df):
    return df.dropna().reset_index(drop=True)


def fill_mean(df):
    df = df.copy()
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        df[col] = df[col].fillna(df[col].mean())
    return df


def fill_median(df):
    df = df.copy()
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        df[col] = df[col].fillna(df[col].median())
    return df


def fill_mode(df):
    df = df.copy()
    for col in df.columns:
        mode = df[col].mode(dropna=True)
        if len(mode) > 0:
            df[col] = df[col].fillna(mode.iloc[0])
    return df


def remove_duplicates(df):
    return df.drop_duplicates().reset_index(drop=True)


def remove_outliers(df):
    df = df.copy()
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    mask = pd.Series(True, index=df.index)
    for col in numeric_cols:
        series = df[col]
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask &= series.between(lower, upper) | series.isna()
    return df[mask].reset_index(drop=True)


def convert_dtypes(df):
    df = df.copy()
    for col in df.columns:
        if df[col].dtype == object:
            converted = pd.to_numeric(df[col], errors="coerce")
            if converted.notna().sum() / max(len(df), 1) > 0.8:
                df[col] = converted
                continue
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().sum() / max(len(df), 1) > 0.8:
                df[col] = parsed
    return df


def normalize(df):
    """Min-max normalization on numeric columns (0-1 range)."""
    df = df.copy()
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        mn, mx = df[col].min(), df[col].max()
        if mx - mn != 0:
            df[col] = (df[col] - mn) / (mx - mn)
    return df


def standardize(df):
    """Z-score standardization on numeric columns."""
    df = df.copy()
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        std = df[col].std()
        if std and std != 0:
            df[col] = (df[col] - df[col].mean()) / std
    return df


def encode_categories(df):
    """Label-encode categorical (object) columns."""
    df = df.copy()
    cat_cols = df.select_dtypes(include=["object"]).columns
    for col in cat_cols:
        le = LabelEncoder()
        non_null = df[col].dropna().astype(str)
        if len(non_null) == 0:
            continue
        df.loc[non_null.index, col] = le.fit_transform(non_null)
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


ACTIONS = {
    "remove_missing": remove_missing,
    "fill_mean": fill_mean,
    "fill_median": fill_median,
    "fill_mode": fill_mode,
    "remove_duplicates": remove_duplicates,
    "remove_outliers": remove_outliers,
    "convert_dtypes": convert_dtypes,
    "normalize": normalize,
    "standardize": standardize,
    "encode_categories": encode_categories,
}

ACTION_LABELS = {
    "remove_missing": "Remove Missing Values",
    "fill_mean": "Fill Mean",
    "fill_median": "Fill Median",
    "fill_mode": "Fill Mode",
    "remove_duplicates": "Remove Duplicates",
    "remove_outliers": "Remove Outliers",
    "convert_dtypes": "Convert Data Types",
    "normalize": "Normalize Data",
    "standardize": "Standardize Data",
    "encode_categories": "Encode Categories",
}
