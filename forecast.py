"""Simple forecasting using scikit-learn Linear Regression."""
import numpy as np
from sklearn.linear_model import LinearRegression


def forecast_series(df, column=None, periods=7):
    """Forecast the next `periods` values of a numeric column using linear regression
    on the row index. Returns a dict with actual values, forecast values and a
    simple confidence band derived from residual standard deviation.
    """
    numeric_cols = list(df.select_dtypes(include=[np.number]).columns)
    if not numeric_cols:
        return None

    if column is None or column not in numeric_cols:
        column = numeric_cols[0]

    series = df[column].dropna().reset_index(drop=True)
    if len(series) < 2:
        return None

    X = np.arange(len(series)).reshape(-1, 1)
    y = series.values

    model = LinearRegression()
    model.fit(X, y)

    y_pred_hist = model.predict(X)
    residual_std = float(np.std(y - y_pred_hist)) if len(y) > 1 else 0.0

    future_X = np.arange(len(series), len(series) + periods).reshape(-1, 1)
    forecast_vals = model.predict(future_X)

    upper = forecast_vals + 1.96 * residual_std
    lower = forecast_vals - 1.96 * residual_std

    return {
        "column": column,
        "actual_index": list(range(len(series))),
        "actual_values": [round(float(v), 4) for v in y],
        "forecast_index": list(range(len(series), len(series) + periods)),
        "forecast_values": [round(float(v), 4) for v in forecast_vals],
        "upper_bound": [round(float(v), 4) for v in upper],
        "lower_bound": [round(float(v), 4) for v in lower],
        "r2_score": round(float(model.score(X, y)), 4),
        "slope": round(float(model.coef_[0]), 6),
        "intercept": round(float(model.intercept_), 4),
        "numeric_columns": numeric_cols,
    }
