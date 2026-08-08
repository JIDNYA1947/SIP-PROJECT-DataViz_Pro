# DataViz Pro

A complete, self-contained **Data Analytics Dashboard** built with pure Python: **Flask, HTML, CSS, Jinja2, Pandas, NumPy, Matplotlib, Plotly, and Scikit-learn**. No React/Vue/Angular, no Node.js, no Bootstrap/Tailwind, no Django, no database — just server-rendered pages and a touch of vanilla JavaScript for interactivity.

## Features

- **Upload** CSV or Excel files — the dataset is profiled automatically on upload.
- **Dashboard** with 8 KPI cards, a data-quality gauge, an auto-generated insights panel, 13 interactive Plotly charts, recent activity, quick actions and a footer KPI bar.
- **Data Cleaning** — remove missing values, fill mean/median/mode, remove duplicates/outliers, convert dtypes, normalize, standardize, encode categories, undo, and download the cleaned dataset.
- **Data Table** — searchable, sortable, paginated table with column visibility toggles and missing/duplicate highlighting.
- **Charts** page — 17 chart types (line, bar, pie, donut, histogram, scatter, box, bubble, heatmap, correlation matrix, area, violin, density, treemap, radar, waterfall, sunburst).
- **Statistics** — mean, median, mode, std dev, variance, quartiles, percentiles, correlation, covariance, skewness, kurtosis, missing %, unique %, min/max/range.
- **KPIs** page with dataset health, quality, average, growth, completion, freshness, and more.
- **Forecasting** — scikit-learn Linear Regression forecasts the next 7 values of any numeric column with a confidence band.
- **Reports** — one-click HTML report containing summary, charts, statistics, KPIs, cleaning summary, forecast, insights and recommendations.
- **Alerts** — automatic detection of high missing values, duplicates, outliers, high correlation, invalid dates, negative values, large file size and memory warnings.
- **Export** — CSV, Excel, HTML report, PDF report, and a full dashboard screenshot (PNG).
- **Settings** — theme, accent color, animation speed, chart color palette, and a dashboard reset.
- **About** page with project description, tech stack, version and license.

## Getting Started

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5000** in your browser and upload a CSV or Excel file.

## Project Structure

```
DataViz-Pro/
│── app.py                 # Flask application & all routes
│── requirements.txt
│── README.md
├── templates/              # Jinja2 templates for every page
├── static/
│   ├── css/                 # style.css, sidebar.css, dashboard.css, upload.css, charts.css, animation.css
│   ├── js/script.js         # vanilla JS: sidebar toggle, theme toggle, search, table interactions
│   └── images/logo.png
├── uploads/                 # uploaded files + per-session pickled dataframes
├── exports/
├── reports/                 # generated HTML reports
└── utils/
    ├── loader.py             # file loading + dataset profiling
    ├── cleaner.py             # cleaning operations
    ├── statistics.py          # descriptive statistics
    ├── charts.py               # Plotly chart generators
    ├── forecast.py              # scikit-learn linear regression forecasting
    ├── report.py                 # HTML report builder
    ├── anomaly.py                 # outliers, insights, alerts, quality score
    └── kpi.py                      # KPI calculations
```

## How data is stored

Since this project intentionally has **no database**, each browser session gets a random token (stored in a signed cookie). The uploaded DataFrame is pickled to `uploads/_state/<token>.pkl`, with a short undo-history stack alongside it. This keeps the app fully self-contained while still supporting multiple concurrent users.

## Notes

- Chart generation gracefully skips chart types that don't apply to the current dataset (e.g. a radar chart needs 3+ numeric columns).
- The PDF export produces a lightweight summary report; the HTML export produces the full interactive report with embedded Plotly charts.
- "Dashboard Screenshot" export uses `html2canvas` (loaded from CDN) to rasterize the current view client-side — no server-side rendering is involved.

## License

MIT License — see the About page in-app for details.
