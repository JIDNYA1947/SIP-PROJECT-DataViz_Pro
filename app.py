"""
DataViz Pro - Data Analytics Dashboard
Pure Python (Flask) + HTML + CSS + Jinja2 + Pandas + NumPy + Matplotlib + Plotly + Scikit-learn.
No React/Vue/Angular/Node/Bootstrap/Tailwind/Django/database.
"""
import os
import io
import json
import pickle
import uuid
from datetime import datetime

import pandas as pd
from flask import (Flask, render_template, request, redirect, url_for,
                    session, send_file, jsonify, flash)

from utils.loader import load_file, profile_dataframe, human_size
from utils.cleaner import ACTIONS, ACTION_LABELS
from utils.statistics import compute_statistics, correlation_matrix, covariance_matrix
from utils.kpi import compute_kpis
from utils.anomaly import generate_insights, generate_alerts, data_quality_score, detect_outliers_iqr
from utils.forecast import forecast_series
from utils.charts import generate_dashboard_charts, generate_all_charts
from utils.report import generate_html_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
STATE_DIR = os.path.join(BASE_DIR, "uploads", "_state")
os.makedirs(STATE_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = "dataviz-pro-secret-key-change-in-production"
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB

NAV_ITEMS = [
    ("dashboard", "Dashboard", "grid"),
    ("upload", "Upload Data", "upload"),
    ("cleaning", "Data Cleaning", "broom"),
    ("table", "Data Table", "table"),
    ("charts", "Charts", "chart"),
    ("statistics", "Statistics", "stats"),
    ("kpi", "KPIs", "target"),
    ("reports", "Reports", "doc"),
    ("forecasting", "Forecasting", "trend"),
    ("alerts", "Alerts", "bell"),
    ("export", "Export Data", "download"),
    ("settings", "Settings", "gear"),
    ("about", "About", "info"),
]


# ---------------------------------------------------------------------------
# Session / state helpers  (dataframes are too large for cookies, so we
# persist them server-side as pickles keyed by a per-browser session token)
# ---------------------------------------------------------------------------
def _token():
    if "sid" not in session:
        session["sid"] = uuid.uuid4().hex
    return session["sid"]


def _df_path(sid=None):
    sid = sid or _token()
    return os.path.join(STATE_DIR, f"{sid}.pkl")


def _history_path(sid=None):
    sid = sid or _token()
    return os.path.join(STATE_DIR, f"{sid}_history.pkl")


def _meta_path(sid=None):
    sid = sid or _token()
    return os.path.join(STATE_DIR, f"{sid}_meta.json")


def has_data():
    return os.path.exists(_df_path())


def get_df():
    path = _df_path()
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return pickle.load(f)


def save_df(df, push_history=True):
    if push_history and has_data():
        history = _load_history()
        history.append(get_df())
        history = history[-15:]  # cap undo stack
        with open(_history_path(), "wb") as f:
            pickle.dump(history, f)
    with open(_df_path(), "wb") as f:
        pickle.dump(df, f)


def _load_history():
    path = _history_path()
    if not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        return pickle.load(f)


def undo_last():
    history = _load_history()
    if not history:
        return False
    last = history.pop()
    with open(_history_path(), "wb") as f:
        pickle.dump(history, f)
    with open(_df_path(), "wb") as f:
        pickle.dump(last, f)
    return True


def get_meta():
    path = _meta_path()
    if not os.path.exists(path):
        return {}
    with open(path, "r") as f:
        return json.load(f)


def save_meta(meta):
    with open(_meta_path(), "w") as f:
        json.dump(meta, f)


def update_meta(**kwargs):
    meta = get_meta()
    meta.update(kwargs)
    save_meta(meta)
    return meta


def log_activity(action):
    meta = get_meta()
    activity = meta.get("activity", [])
    activity.insert(0, {"action": action, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    meta["activity"] = activity[:20]
    save_meta(meta)


def get_settings():
    meta = get_meta()
    return meta.get("settings", {
        "theme": "dark",
        "accent": "#8b5cf6",
        "animation_speed": "normal",
        "chart_colors": "purple",
    })


# ---------------------------------------------------------------------------
# Template context
# ---------------------------------------------------------------------------
@app.context_processor
def inject_globals():
    meta = get_meta()
    return {
        "nav_items": NAV_ITEMS,
        "current_file": meta.get("filename", "No file uploaded"),
        "has_data": has_data(),
        "settings": get_settings(),
        "now": datetime.now(),
    }


def require_data():
    """Returns True if data is loaded, else the caller should redirect."""
    return has_data()


# ---------------------------------------------------------------------------
# Core routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    if has_data():
        return redirect(url_for("dashboard"))
    return redirect(url_for("upload"))


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            flash("Please choose a CSV or Excel file.", "error")
            return redirect(url_for("upload"))

        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in (".csv", ".xlsx", ".xls"):
            flash("Unsupported file type. Please upload CSV or Excel.", "error")
            return redirect(url_for("upload"))

        sid = _token()
        saved_name = f"{sid}{ext}"
        save_path = os.path.join(UPLOAD_DIR, saved_name)
        file.save(save_path)

        try:
            df = load_file(save_path)
        except Exception as e:
            flash(f"Failed to read file: {e}", "error")
            return redirect(url_for("upload"))

        save_df(df, push_history=False)
        # clear undo history on new upload
        if os.path.exists(_history_path()):
            os.remove(_history_path())

        meta = get_meta()
        total_uploads = meta.get("total_uploads", 0) + 1
        update_meta(filename=file.filename, saved_path=save_path, upload_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), total_uploads=total_uploads)
        log_activity(f"Uploaded file: {file.filename}")

        return redirect(url_for("dashboard"))

    return render_template("upload.html", page="upload")


@app.route("/dashboard")
def dashboard():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    meta = get_meta()
    profile = profile_dataframe(df, meta.get("saved_path"))
    insights = generate_insights(df, profile)
    quality_score = data_quality_score(df, profile)

    fdata = None
    if profile["numeric_cols"]:
        fdata = forecast_series(df, periods=7)

    charts = generate_dashboard_charts(df, forecast_data=fdata)
    kpis = compute_kpis(df, profile)
    activity = meta.get("activity", [])[:6]

    return render_template("dashboard.html", page="dashboard", profile=profile, insights=insights,
                            quality_score=quality_score, charts=charts, kpis=kpis, activity=activity,
                            preview=df.head(8).to_html(classes="mini-table", border=0, na_rep="—"))


@app.route("/cleaning", methods=["GET"])
def cleaning():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    history_len = len(_load_history())
    return render_template("cleaning.html", page="cleaning", profile=profile, actions=ACTION_LABELS,
                            history_len=history_len,
                            preview_before=df.head(6).to_html(classes="mini-table", border=0, na_rep="—"))


@app.route("/cleaning/action/<action_name>", methods=["POST"])
def cleaning_action(action_name):
    if not require_data():
        return jsonify({"error": "No data loaded"}), 400
    if action_name not in ACTIONS:
        return jsonify({"error": "Unknown action"}), 400
    df = get_df()
    try:
        new_df = ACTIONS[action_name](df)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    save_df(new_df, push_history=True)
    log_activity(f"Cleaning: {ACTION_LABELS[action_name]}")
    meta = get_meta()
    steps = meta.get("cleaning_steps", 0) + 1
    update_meta(cleaning_steps=steps)
    profile = profile_dataframe(new_df, meta.get("saved_path"))
    return jsonify({
        "success": True,
        "rows": profile["rows"],
        "columns": profile["columns"],
        "missing": profile["missing_values"],
        "duplicates": profile["duplicate_rows"],
        "preview": new_df.head(6).to_html(classes="mini-table", border=0, na_rep="—"),
    })


@app.route("/cleaning/undo", methods=["POST"])
def cleaning_undo():
    ok = undo_last()
    if not ok:
        return jsonify({"error": "Nothing to undo"}), 400
    log_activity("Undo cleaning step")
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    return jsonify({
        "success": True,
        "rows": profile["rows"],
        "columns": profile["columns"],
        "missing": profile["missing_values"],
        "duplicates": profile["duplicate_rows"],
        "preview": df.head(6).to_html(classes="mini-table", border=0, na_rep="—"),
    })


@app.route("/cleaning/download")
def cleaning_download():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name="cleaned_dataset.csv")


@app.route("/table")
def table():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    return render_template("table.html", page="table", profile=profile, columns=list(df.columns))


@app.route("/api/table")
def api_table():
    if not require_data():
        return jsonify({"error": "No data"}), 400
    df = get_df()
    search = request.args.get("search", "").strip()
    sort_col = request.args.get("sort_col", "")
    sort_dir = request.args.get("sort_dir", "asc")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 15))

    filtered = df.copy()
    if search:
        mask = filtered.astype(str).apply(lambda row: row.str.contains(search, case=False, na=False)).any(axis=1)
        filtered = filtered[mask]

    if sort_col and sort_col in filtered.columns:
        filtered = filtered.sort_values(sort_col, ascending=(sort_dir == "asc"), na_position="last")

    total = len(filtered)
    start = (page - 1) * per_page
    end = start + per_page
    page_df = filtered.iloc[start:end]

    dup_mask = df.duplicated(keep=False)
    dup_indexes = set(df[dup_mask].index)

    rows = []
    for idx, row in page_df.iterrows():
        cells = []
        for col in df.columns:
            val = row[col]
            is_missing = bool(pd.isna(val))
            cells.append({"value": "" if is_missing else str(val), "missing": is_missing})
        rows.append({"cells": cells, "duplicate": idx in dup_indexes})

    return jsonify({
        "columns": list(df.columns),
        "rows": rows,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": max(1, (total + per_page - 1) // per_page),
    })


@app.route("/table/download")
def table_download():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    search = request.args.get("search", "").strip()
    if search:
        mask = df.astype(str).apply(lambda row: row.str.contains(search, case=False, na=False)).any(axis=1)
        df = df[mask]
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name="filtered_data.csv")


@app.route("/charts")
def charts_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    charts = generate_all_charts(df)
    return render_template("charts.html", page="charts", profile=profile, charts=charts)


@app.route("/statistics")
def statistics_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    stats = compute_statistics(df)
    corr = correlation_matrix(df)
    cov = covariance_matrix(df)
    corr_html = corr.to_html(classes="mini-table", border=0) if corr is not None else None
    cov_html = cov.to_html(classes="mini-table", border=0) if cov is not None else None
    return render_template("statistics.html", page="statistics", profile=profile, stats=stats,
                            corr_html=corr_html, cov_html=cov_html)


@app.route("/kpi")
def kpi_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    meta = get_meta()
    profile = profile_dataframe(df, meta.get("saved_path"))
    kpis = compute_kpis(df, profile, cleaning_steps_count=meta.get("cleaning_steps", 0))
    return render_template("kpi.html", page="kpi", profile=profile, kpis=kpis)


@app.route("/forecasting", methods=["GET", "POST"])
def forecasting_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    column = request.form.get("column") if request.method == "POST" else request.args.get("column")
    periods = int(request.args.get("periods", 7))
    fdata = forecast_series(df, column=column, periods=periods) if profile["numeric_cols"] else None
    from utils.charts import chart_forecast
    chart = chart_forecast(fdata, "Actual vs Forecast") if fdata else None
    if fdata:
        log_activity(f"Forecast generated for '{fdata['column']}'")
    return render_template("forecasting.html", page="forecasting", profile=profile, forecast=fdata, chart=chart)


@app.route("/reports", methods=["GET", "POST"])
def reports_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    meta = get_meta()
    profile = profile_dataframe(df, meta.get("saved_path"))
    generated = None
    if request.method == "POST":
        stats = compute_statistics(df)
        kpis = compute_kpis(df, profile, cleaning_steps_count=meta.get("cleaning_steps", 0))
        insights = generate_insights(df, profile)
        alerts = generate_alerts(df, profile)
        charts = generate_dashboard_charts(df, forecast_data=forecast_series(df) if profile["numeric_cols"] else None)
        fdata = forecast_series(df) if profile["numeric_cols"] else None
        path, html = generate_html_report(meta.get("filename", "dataset"), profile, stats, kpis, insights, alerts, charts, fdata, REPORT_DIR)
        update_meta(last_report=os.path.basename(path))
        log_activity("Report generated")
        generated = os.path.basename(path)
    return render_template("reports.html", page="reports", profile=profile, generated=generated,
                            last_report=meta.get("last_report"))


@app.route("/reports/download/<name>")
def reports_download(name):
    path = os.path.join(REPORT_DIR, name)
    if not os.path.exists(path):
        flash("Report not found.", "error")
        return redirect(url_for("reports_page"))
    return send_file(path, as_attachment=True, download_name=name)


@app.route("/alerts")
def alerts_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    alerts = generate_alerts(df, profile)
    return render_template("alerts.html", page="alerts", profile=profile, alerts=alerts)


@app.route("/export")
def export_page():
    if not require_data():
        return redirect(url_for("upload"))
    df = get_df()
    profile = profile_dataframe(df, get_meta().get("saved_path"))
    return render_template("export.html", page="export", profile=profile)


@app.route("/export/csv")
def export_csv():
    df = get_df()
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    log_activity("Exported CSV")
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name="dataviz_export.csv")


@app.route("/export/excel")
def export_excel():
    df = get_df()
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Data")
    buf.seek(0)
    log_activity("Exported Excel")
    return send_file(buf, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                      as_attachment=True, download_name="dataviz_export.xlsx")


@app.route("/export/html")
def export_html():
    df = get_df()
    meta = get_meta()
    profile = profile_dataframe(df, meta.get("saved_path"))
    stats = compute_statistics(df)
    kpis = compute_kpis(df, profile, cleaning_steps_count=meta.get("cleaning_steps", 0))
    insights = generate_insights(df, profile)
    alerts = generate_alerts(df, profile)
    fdata = forecast_series(df) if profile["numeric_cols"] else None
    charts = generate_dashboard_charts(df, forecast_data=fdata)
    path, html = generate_html_report(meta.get("filename", "dataset"), profile, stats, kpis, insights, alerts, charts, fdata, REPORT_DIR)
    log_activity("Exported HTML report")
    return send_file(path, as_attachment=True, download_name="dataviz_report.html")


@app.route("/export/pdf")
def export_pdf():
    df = get_df()
    meta = get_meta()
    profile = profile_dataframe(df, meta.get("saved_path"))
    kpis = compute_kpis(df, profile, cleaning_steps_count=meta.get("cleaning_steps", 0))
    insights = generate_insights(df, profile)

    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "DataViz Pro - Analytics Report", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"File: {meta.get('filename', 'dataset')}  |  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Dataset Summary", ln=True)
    pdf.set_font("Helvetica", "", 11)
    for label, val in [("Rows", profile["rows"]), ("Columns", profile["columns"]),
                        ("Missing Values", profile["missing_values"]), ("Duplicate Rows", profile["duplicate_rows"]),
                        ("Numeric Columns", profile["n_numeric"]), ("Categorical Columns", profile["n_categorical"]),
                        ("File Size", profile["file_size_human"]), ("Memory Usage", profile["memory_human"])]:
        pdf.cell(0, 7, f"{label}: {val}", ln=True)

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "KPIs", ln=True)
    pdf.set_font("Helvetica", "", 11)
    for label, val in [("Data Quality", f"{kpis['data_quality']}/100"), ("Completion", f"{kpis['completion']}%"),
                        ("Average", kpis["average"]), ("Growth", f"{kpis['growth']}%"),
                        ("Cleaning Score", kpis["cleaning_score"])]:
        pdf.cell(0, 7, f"{label}: {val}", ln=True)

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Insights", ln=True)
    pdf.set_font("Helvetica", "", 10)
    import textwrap
    for i in insights:
        safe = i.encode("latin-1", "replace").decode("latin-1")
        wrapped = textwrap.wrap(f"- {safe}", width=95, break_long_words=True, break_on_hyphens=True) or [""]
        for line in wrapped:
            pdf.cell(0, 6, line, ln=True)

    out = io.BytesIO(pdf.output(dest="S"))
    out.seek(0)
    log_activity("Exported PDF report")
    return send_file(out, mimetype="application/pdf", as_attachment=True, download_name="dataviz_report.pdf")


@app.route("/settings", methods=["GET", "POST"])
def settings_page():
    if request.method == "POST":
        settings = {
            "theme": request.form.get("theme", "dark"),
            "accent": request.form.get("accent", "#8b5cf6"),
            "animation_speed": request.form.get("animation_speed", "normal"),
            "chart_colors": request.form.get("chart_colors", "purple"),
        }
        update_meta(settings=settings)
        flash("Settings saved.", "success")
        return redirect(url_for("settings_page"))
    return render_template("settings.html", page="settings")


@app.route("/settings/reset", methods=["POST"])
def settings_reset():
    sid = _token()
    for p in [_df_path(sid), _history_path(sid), _meta_path(sid)]:
        if os.path.exists(p):
            os.remove(p)
    flash("Dashboard has been reset.", "success")
    return redirect(url_for("upload"))


@app.route("/about")
def about_page():
    return render_template("about.html", page="about")


# ---------------------------------------------------------------------------
# JSON API for live search bar (top navbar)
# ---------------------------------------------------------------------------
ENDPOINT_MAP = {
    "dashboard": "dashboard",
    "upload": "upload",
    "cleaning": "cleaning",
    "table": "table",
    "charts": "charts_page",
    "statistics": "statistics_page",
    "kpi": "kpi_page",
    "reports": "reports_page",
    "forecasting": "forecasting_page",
    "alerts": "alerts_page",
    "export": "export_page",
    "settings": "settings_page",
    "about": "about_page",
}


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").lower().strip()
    if not q:
        return jsonify([])
    results = []
    for key, label, _ in NAV_ITEMS:
        if q in label.lower():
            results.append({"label": label, "url": url_for(ENDPOINT_MAP[key])})
    return jsonify(results[:8])


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
