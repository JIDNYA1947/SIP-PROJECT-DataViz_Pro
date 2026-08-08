"""HTML report generation."""
import os
from datetime import datetime


def generate_html_report(filename, profile, stats, kpis, insights, alerts, charts, forecast_data, reports_dir):
    rows_html = ""
    for col, s in stats.items():
        rows_html += f"""<tr><td>{col}</td><td>{s['mean']}</td><td>{s['median']}</td><td>{s['std']}</td>
        <td>{s['min']}</td><td>{s['max']}</td><td>{s['missing_pct']}%</td></tr>"""

    insights_html = "".join(f"<li>{i}</li>" for i in insights)
    alerts_html = "".join(f"<li><strong>[{a['severity'].upper()}] {a['title']}:</strong> {a['message']}</li>" for a in alerts)

    charts_html = ""
    for name, div in charts.items():
        if div:
            charts_html += f"<div class='chart-block'><h3>{name}</h3>{div}</div>"

    forecast_html = ""
    if forecast_data:
        forecast_html = f"""
        <p>Forecast column: <strong>{forecast_data['column']}</strong> | R² score: {forecast_data['r2_score']}</p>
        <p>Next {len(forecast_data['forecast_values'])} predicted values: {forecast_data['forecast_values']}</p>
        """

    recommendations = []
    if profile["missing_pct"] > 5:
        recommendations.append("Consider imputing or removing missing values before further analysis.")
    if profile["duplicate_rows"] > 0:
        recommendations.append("Remove duplicate rows to avoid skewed aggregate statistics.")
    if not recommendations:
        recommendations.append("Dataset is in good shape — proceed with modeling or reporting.")
    recs_html = "".join(f"<li>{r}</li>" for r in recommendations)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>DataViz Pro Report - {filename}</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
body {{ background:#0e1024; color:#e5e7f5; font-family: 'Segoe UI', Arial, sans-serif; padding:30px; }}
h1 {{ background: linear-gradient(90deg,#8b5cf6,#6366f1); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
h2 {{ color:#a78bfa; border-bottom:1px solid #2b2f55; padding-bottom:8px; margin-top:40px; }}
table {{ width:100%; border-collapse:collapse; margin-top:10px; }}
th, td {{ padding:8px 12px; border:1px solid #2b2f55; text-align:left; }}
th {{ background:#171a3a; }}
.kpi-grid {{ display:flex; flex-wrap:wrap; gap:14px; }}
.kpi-card {{ background:#171a3a; border:1px solid #2b2f55; border-radius:12px; padding:16px 20px; min-width:150px; }}
.kpi-card span {{ display:block; color:#8b93c7; font-size:12px; }}
.kpi-card strong {{ font-size:22px; color:#fff; }}
.chart-block {{ margin-bottom:30px; background:#12142c; border-radius:12px; padding:10px; }}
ul {{ line-height:1.8; }}
.meta {{ color:#8b93c7; }}
</style>
</head>
<body>
<h1>DataViz Pro — Analytics Report</h1>
<p class="meta">File: {filename} &nbsp;|&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

<h2>Dataset Summary</h2>
<div class="kpi-grid">
<div class="kpi-card"><span>Rows</span><strong>{profile['rows']}</strong></div>
<div class="kpi-card"><span>Columns</span><strong>{profile['columns']}</strong></div>
<div class="kpi-card"><span>Missing Values</span><strong>{profile['missing_values']}</strong></div>
<div class="kpi-card"><span>Duplicate Rows</span><strong>{profile['duplicate_rows']}</strong></div>
<div class="kpi-card"><span>Numeric Columns</span><strong>{profile['n_numeric']}</strong></div>
<div class="kpi-card"><span>Categorical Columns</span><strong>{profile['n_categorical']}</strong></div>
<div class="kpi-card"><span>File Size</span><strong>{profile['file_size_human']}</strong></div>
<div class="kpi-card"><span>Memory Usage</span><strong>{profile['memory_human']}</strong></div>
</div>

<h2>KPIs</h2>
<div class="kpi-grid">
<div class="kpi-card"><span>Data Quality</span><strong>{kpis['data_quality']}/100</strong></div>
<div class="kpi-card"><span>Completion</span><strong>{kpis['completion']}%</strong></div>
<div class="kpi-card"><span>Average</span><strong>{kpis['average']}</strong></div>
<div class="kpi-card"><span>Growth</span><strong>{kpis['growth']}%</strong></div>
<div class="kpi-card"><span>Cleaning Score</span><strong>{kpis['cleaning_score']}</strong></div>
</div>

<h2>Charts</h2>
{charts_html}

<h2>Statistics</h2>
<table>
<tr><th>Column</th><th>Mean</th><th>Median</th><th>Std Dev</th><th>Min</th><th>Max</th><th>Missing %</th></tr>
{rows_html}
</table>

<h2>Cleaning Summary</h2>
<p>{profile['duplicate_rows']} duplicate rows and {profile['missing_values']} missing values were identified during profiling.</p>

<h2>Forecast</h2>
{forecast_html if forecast_html else '<p>No forecast available (insufficient numeric data).</p>'}

<h2>Insights</h2>
<ul>{insights_html}</ul>

<h2>Alerts</h2>
<ul>{alerts_html if alerts_html else '<li>No active alerts.</li>'}</ul>

<h2>Recommendations</h2>
<ul>{recs_html}</ul>

</body>
</html>"""

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(reports_dir, f"report_{ts}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path, html
