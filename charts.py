"""Plotly chart generation utilities. Every function returns an HTML div string
(or None if the chart cannot be built from the given data) so it can be dropped
straight into a Jinja2 template.
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

TEMPLATE_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#cdd3ee", family="Inter, Segoe UI, sans-serif", size=12),
    margin=dict(l=40, r=20, t=50, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
    colorway=["#8b5cf6", "#6366f1", "#22d3ee", "#f472b6", "#34d399", "#fbbf24", "#f87171", "#60a5fa"],
    xaxis=dict(gridcolor="rgba(148,163,255,0.08)", zerolinecolor="rgba(148,163,255,0.08)"),
    yaxis=dict(gridcolor="rgba(148,163,255,0.08)", zerolinecolor="rgba(148,163,255,0.08)"),
)


def _style(fig, title=None, height=360):
    fig.update_layout(**TEMPLATE_LAYOUT, height=height)
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=15, color="#f1f2fb")))
    return fig


def _to_html(fig):
    return pio.to_html(fig, full_html=False, include_plotlyjs=False, config={"displayModeBar": False, "responsive": True})


def _num_cols(df):
    return list(df.select_dtypes(include=[np.number]).columns)


def _cat_cols(df):
    return list(df.select_dtypes(include=["object", "category", "bool"]).columns)


def chart_line(df, title="Trend Line"):
    nums = _num_cols(df)
    if not nums:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=list(range(len(df))), y=df[nums[0]], mode="lines", line=dict(width=2, color="#8b5cf6"), fill="tozeroy", fillcolor="rgba(139,92,246,0.15)"))
    return _to_html(_style(fig, title))


def chart_monthly_trend(df, title="Monthly Trend"):
    nums, dates = _num_cols(df), _date_like_cols(df)
    if not nums or not dates:
        return None
    d = df.copy()
    d[dates[0]] = pd.to_datetime(d[dates[0]], errors="coerce")
    d = d.dropna(subset=[dates[0]])
    if d.empty:
        return None
    d["month"] = d[dates[0]].dt.to_period("M").astype(str)
    grouped = d.groupby("month")[nums[0]].sum().reset_index()
    fig = px.bar(grouped, x="month", y=nums[0])
    return _to_html(_style(fig, title))


def _date_like_cols(df):
    cols = list(df.select_dtypes(include=["datetime64[ns]", "datetime64"]).columns)
    if cols:
        return cols
    for c in df.columns:
        if df[c].dtype == object:
            sample = df[c].dropna().astype(str).head(15)
            if len(sample) == 0:
                continue
            parsed = pd.to_datetime(sample, errors="coerce")
            if parsed.notna().mean() > 0.8:
                cols.append(c)
    return cols


def chart_missing_heatmap(df, title="Missing Values Heatmap"):
    if df.empty:
        return None
    mat = df.isna().astype(int)
    if mat.shape[1] == 0:
        return None
    sample = mat.iloc[: min(200, len(mat))]
    fig = go.Figure(data=go.Heatmap(z=sample.T.values, x=list(range(len(sample))), y=sample.columns, colorscale=[[0, "#1a1f3a"], [1, "#f472b6"]], showscale=False))
    return _to_html(_style(fig, title))


def chart_correlation_heatmap(df, title="Correlation Heatmap"):
    nums = _num_cols(df)
    if len(nums) < 2:
        return None
    corr = df[nums].corr(numeric_only=True)
    fig = go.Figure(data=go.Heatmap(z=corr.values, x=corr.columns, y=corr.columns, colorscale="Purples", zmid=0, text=corr.round(2).values, texttemplate="%{text}"))
    return _to_html(_style(fig, title))


def chart_donut(df, title="Donut Chart"):
    cats = _cat_cols(df)
    if not cats:
        return None
    vc = df[cats[0]].value_counts().head(8)
    fig = go.Figure(data=[go.Pie(labels=vc.index, values=vc.values, hole=0.55)])
    return _to_html(_style(fig, title))


def chart_pie(df, title="Pie Chart"):
    cats = _cat_cols(df)
    if not cats:
        return None
    vc = df[cats[0]].value_counts().head(8)
    fig = go.Figure(data=[go.Pie(labels=vc.index, values=vc.values)])
    return _to_html(_style(fig, title))


def chart_bar(df, title="Bar Chart"):
    cats, nums = _cat_cols(df), _num_cols(df)
    if cats and nums:
        grouped = df.groupby(cats[0])[nums[0]].sum().reset_index().sort_values(nums[0], ascending=False).head(12)
        fig = px.bar(grouped, x=cats[0], y=nums[0])
    elif nums:
        fig = px.bar(x=list(range(min(30, len(df)))), y=df[nums[0]].head(30))
    else:
        return None
    return _to_html(_style(fig, title))


def chart_histogram(df, title="Histogram"):
    nums = _num_cols(df)
    if not nums:
        return None
    fig = px.histogram(df, x=nums[0], nbins=30)
    return _to_html(_style(fig, title))


def chart_box(df, title="Box Plot"):
    nums = _num_cols(df)
    if not nums:
        return None
    fig = go.Figure()
    for col in nums[:5]:
        fig.add_trace(go.Box(y=df[col], name=col))
    return _to_html(_style(fig, title))


def chart_scatter(df, title="Scatter Plot"):
    nums = _num_cols(df)
    if len(nums) < 2:
        return None
    fig = px.scatter(df, x=nums[0], y=nums[1], opacity=0.75)
    return _to_html(_style(fig, title))


def chart_bubble(df, title="Bubble Chart"):
    nums = _num_cols(df)
    if len(nums) < 3:
        return chart_scatter(df, title="Bubble Chart") if len(nums) >= 2 else None
    fig = px.scatter(df, x=nums[0], y=nums[1], size=df[nums[2]].abs(), opacity=0.7)
    return _to_html(_style(fig, title))


def chart_area(df, title="Area Chart"):
    nums = _num_cols(df)
    if not nums:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=list(range(len(df))), y=df[nums[0]], fill="tozeroy", mode="lines", line=dict(color="#22d3ee")))
    return _to_html(_style(fig, title))


def chart_stacked_bar(df, title="Stacked Bar Chart"):
    cats, nums = _cat_cols(df), _num_cols(df)
    if len(cats) < 1 or len(nums) < 1:
        return None
    top_cats = df[cats[0]].value_counts().head(8).index
    d = df[df[cats[0]].isin(top_cats)]
    fig = go.Figure()
    for col in nums[:3]:
        grouped = d.groupby(cats[0])[col].sum()
        fig.add_trace(go.Bar(x=grouped.index, y=grouped.values, name=col))
    fig.update_layout(barmode="stack")
    return _to_html(_style(fig, title))


def chart_violin(df, title="Violin Plot"):
    nums = _num_cols(df)
    if not nums:
        return None
    fig = go.Figure()
    for col in nums[:4]:
        fig.add_trace(go.Violin(y=df[col], name=col, box_visible=True, meanline_visible=True))
    return _to_html(_style(fig, title))


def chart_density(df, title="Density Plot"):
    nums = _num_cols(df)
    if not nums:
        return None
    fig = px.histogram(df, x=nums[0], nbins=40, histnorm="probability density", marginal=None)
    fig.update_traces(opacity=0.8)
    return _to_html(_style(fig, title))


def chart_treemap(df, title="Treemap"):
    cats = _cat_cols(df)
    nums = _num_cols(df)
    if not cats:
        return None
    vc = df[cats[0]].value_counts().head(12).reset_index()
    vc.columns = [cats[0], "count"]
    fig = px.treemap(vc, path=[cats[0]], values="count")
    return _to_html(_style(fig, title))


def chart_radar(df, title="Radar Chart"):
    nums = _num_cols(df)
    if len(nums) < 3:
        return None
    means = df[nums[:8]].mean()
    normed = (means - means.min()) / (means.max() - means.min() + 1e-9)
    fig = go.Figure(data=go.Scatterpolar(r=list(normed.values) + [normed.values[0]], theta=list(normed.index) + [normed.index[0]], fill="toself", line=dict(color="#8b5cf6")))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(visible=True, gridcolor="rgba(148,163,255,0.15)")))
    return _to_html(_style(fig, title))


def chart_waterfall(df, title="Waterfall Chart"):
    cats, nums = _cat_cols(df), _num_cols(df)
    if not cats or not nums:
        return None
    grouped = df.groupby(cats[0])[nums[0]].sum().head(10)
    fig = go.Figure(go.Waterfall(x=list(grouped.index), y=list(grouped.values), connector=dict(line=dict(color="rgba(148,163,255,0.3)"))))
    return _to_html(_style(fig, title))


def chart_sunburst(df, title="Sunburst Chart"):
    cats = _cat_cols(df)
    if len(cats) < 1:
        return None
    if len(cats) >= 2:
        grouped = df.groupby([cats[0], cats[1]]).size().reset_index(name="count")
        fig = px.sunburst(grouped, path=[cats[0], cats[1]], values="count")
    else:
        vc = df[cats[0]].value_counts().head(10).reset_index()
        vc.columns = [cats[0], "count"]
        fig = px.sunburst(vc, path=[cats[0]], values="count")
    return _to_html(_style(fig, title))


def chart_forecast(forecast_data, title="Forecast Chart"):
    if not forecast_data:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=forecast_data["actual_index"], y=forecast_data["actual_values"], mode="lines", name="Actual", line=dict(color="#60a5fa", width=2)))
    fig.add_trace(go.Scatter(x=forecast_data["forecast_index"], y=forecast_data["forecast_values"], mode="lines+markers", name="Forecast", line=dict(color="#f472b6", width=2, dash="dash")))
    fig.add_trace(go.Scatter(x=forecast_data["forecast_index"] + forecast_data["forecast_index"][::-1],
                              y=forecast_data["upper_bound"] + forecast_data["lower_bound"][::-1],
                              fill="toself", fillcolor="rgba(244,114,182,0.12)", line=dict(color="rgba(0,0,0,0)"), name="Confidence", showlegend=True))
    return _to_html(_style(fig, title, height=400))


def generate_dashboard_charts(df, forecast_data=None):
    """Charts shown on the main dashboard page."""
    return {
        "trend_line": chart_line(df, "Trend Line"),
        "monthly_trend": chart_monthly_trend(df, "Monthly Trend"),
        "forecast": chart_forecast(forecast_data, "Forecast Chart"),
        "missing_heatmap": chart_missing_heatmap(df, "Missing Values Heatmap"),
        "correlation_heatmap": chart_correlation_heatmap(df, "Correlation Heatmap"),
        "donut": chart_donut(df, "Donut Chart"),
        "pie": chart_pie(df, "Pie Chart"),
        "bar": chart_bar(df, "Bar Chart"),
        "histogram": chart_histogram(df, "Histogram"),
        "box": chart_box(df, "Box Plot"),
        "scatter": chart_scatter(df, "Scatter Plot"),
        "area": chart_area(df, "Area Chart"),
        "stacked_bar": chart_stacked_bar(df, "Stacked Bar Chart"),
    }


def generate_all_charts(df):
    """Extended chart set for the Charts page."""
    return {
        "Line Chart": chart_line(df, "Line Chart"),
        "Bar Chart": chart_bar(df, "Bar Chart"),
        "Pie Chart": chart_pie(df, "Pie Chart"),
        "Donut Chart": chart_donut(df, "Donut Chart"),
        "Histogram": chart_histogram(df, "Histogram"),
        "Scatter Plot": chart_scatter(df, "Scatter Plot"),
        "Box Plot": chart_box(df, "Box Plot"),
        "Bubble Chart": chart_bubble(df, "Bubble Chart"),
        "Missing Heatmap": chart_missing_heatmap(df, "Missing Values Heatmap"),
        "Correlation Matrix": chart_correlation_heatmap(df, "Correlation Matrix"),
        "Area Chart": chart_area(df, "Area Chart"),
        "Violin Plot": chart_violin(df, "Violin Plot"),
        "Density Plot": chart_density(df, "Density Plot"),
        "Treemap": chart_treemap(df, "Treemap"),
        "Radar Chart": chart_radar(df, "Radar Chart"),
        "Waterfall Chart": chart_waterfall(df, "Waterfall Chart"),
        "Sunburst Chart": chart_sunburst(df, "Sunburst Chart"),
    }
