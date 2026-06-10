"""
app.py — Flask application entry point
Data Cleaning & Reporting Automation API
"""

import os
import uuid
import json
import traceback
import pandas as pd
from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import Config
from core.cleaner import DataCleaner
from core.preprocessor import DataPreprocessor
from core.reporter import DataReporter
from core.visualizer import DataVisualizer
from core.exporter import DataExporter

# --------------------------------------------------------------------------
# App factory
# --------------------------------------------------------------------------
app = Flask(__name__, static_folder="frontend", static_url_path="")
app.config.from_object(Config)
Config.init_app(app)
CORS(app)

# In-memory session store  {session_id: {"df": DataFrame, "cleaned_df": DataFrame, ...}}
SESSIONS = {}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]
    )


def load_dataframe(filepath: str) -> pd.DataFrame:
    ext = filepath.rsplit(".", 1)[1].lower()
    if ext == "csv":
        # Try to detect encoding
        import chardet
        with open(filepath, "rb") as f:
            enc = chardet.detect(f.read(100_000))["encoding"] or "utf-8"
        return pd.read_csv(filepath, encoding=enc)
    elif ext in ("xlsx", "xls"):
        return pd.read_excel(filepath, engine="openpyxl")
    raise ValueError(f"Unsupported file type: {ext}")


def df_preview(df: pd.DataFrame, n: int = 100) -> dict:
    """Return a JSON-serialisable preview dict."""
    preview_df = df.head(n).copy()
    # Convert datetime columns to string for JSON
    for col in preview_df.select_dtypes(include=["datetime64[ns]"]).columns:
        preview_df[col] = preview_df[col].astype(str)
    # Replace NaN/Inf
    preview_df = preview_df.replace([float("inf"), float("-inf")], None)
    preview_df = preview_df.where(pd.notna(preview_df), None)

    return {
        "columns": list(preview_df.columns),
        "rows": preview_df.values.tolist(),
        "total_rows": len(df),
        "total_cols": len(df.columns),
    }


# --------------------------------------------------------------------------
# Routes — static SPA
# --------------------------------------------------------------------------
@app.route("/")
def index():
    return send_from_directory("frontend", "index.html")


# --------------------------------------------------------------------------
# API: Upload
# --------------------------------------------------------------------------
@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Only CSV and Excel (.xlsx/.xls) files are supported"}), 400

    session_id = str(uuid.uuid4())
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], f"{session_id}_{filename}")
    file.save(filepath)

    try:
        df = load_dataframe(filepath)
    except Exception as e:
        os.remove(filepath)
        return jsonify({"error": f"Could not parse file: {str(e)}"}), 422

    # Store session
    SESSIONS[session_id] = {
        "df": df,
        "cleaned_df": None,
        "cleaning_report": None,
        "analysis_report": None,
        "filename": filename,
        "filepath": filepath,
    }

    # Quick data quality preview
    missing_summary = df.isnull().sum()
    missing_cols = {k: int(v) for k, v in missing_summary.items() if v > 0}
    duplicate_count = int(df.duplicated().sum())

    return jsonify({
        "session_id": session_id,
        "filename": filename,
        "preview": df_preview(df, n=app.config["MAX_PREVIEW_ROWS"]),
        "quick_stats": {
            "total_rows": int(df.shape[0]),
            "total_cols": int(df.shape[1]),
            "missing_cols": missing_cols,
            "duplicate_rows": duplicate_count,
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        },
    })


# --------------------------------------------------------------------------
# API: Clean
# --------------------------------------------------------------------------
@app.route("/api/clean", methods=["POST"])
def clean():
    data = request.get_json()
    session_id = data.get("session_id")
    if not session_id or session_id not in SESSIONS:
        return jsonify({"error": "Invalid or expired session"}), 400

    session = SESSIONS[session_id]
    df = session["df"].copy()

    # Options from frontend
    opts = data.get("options", {})
    missing_strategy   = opts.get("missing_strategy", "mean")
    remove_duplicates  = opts.get("remove_duplicates", True)
    standardize_text   = opts.get("standardize_text", True)
    convert_dtypes     = opts.get("convert_dtypes", True)
    remove_outliers    = opts.get("remove_outliers", False)
    normalize          = opts.get("normalize", False)
    normalize_method   = opts.get("normalize_method", "minmax")
    encode_categoricals = opts.get("encode_categoricals", False)
    format_dates       = opts.get("format_dates", True)

    try:
        # --- Cleaning ---
        cleaner = DataCleaner(df)
        if missing_strategy:
            cleaner.handle_missing_values(strategy=missing_strategy)
        if remove_duplicates:
            cleaner.remove_duplicates()
        if standardize_text:
            cleaner.standardize_text()
        if convert_dtypes:
            cleaner.convert_dtypes()
        cleaner.handle_outliers(remove=remove_outliers)
        cleaned_df, cleaning_report = cleaner.get_result()

        # --- Preprocessing ---
        preprocessor = DataPreprocessor(cleaned_df)
        preprocessor.clean_strings()
        if format_dates:
            preprocessor.format_dates()
        if normalize:
            preprocessor.normalize(method=normalize_method)
        if encode_categoricals:
            preprocessor.encode_categoricals()
        cleaned_df, preprocess_report = preprocessor.get_result()

        # Merge preprocessing steps into cleaning report
        cleaning_report["steps"].extend(preprocess_report.get("steps", []))

        # Store result
        session["cleaned_df"] = cleaned_df
        session["cleaning_report"] = cleaning_report

        return jsonify({
            "success": True,
            "cleaning_report": cleaning_report,
            "preview": df_preview(cleaned_df),
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# --------------------------------------------------------------------------
# API: Report & Visualize
# --------------------------------------------------------------------------
@app.route("/api/report", methods=["POST"])
def report():
    data = request.get_json()
    session_id = data.get("session_id")
    if not session_id or session_id not in SESSIONS:
        return jsonify({"error": "Invalid or expired session"}), 400

    session = SESSIONS[session_id]
    original_df = session["df"]
    cleaned_df  = session.get("cleaned_df", original_df)

    try:
        # Analysis report
        reporter = DataReporter(original_df, cleaned_df)
        analysis_report = reporter.generate()
        session["analysis_report"] = analysis_report

        # Charts
        visualizer = DataVisualizer(cleaned_df)
        charts = visualizer.generate_all_charts()

        return jsonify({
            "success": True,
            "report": analysis_report,
            "charts": charts,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# --------------------------------------------------------------------------
# API: Download
# --------------------------------------------------------------------------
@app.route("/api/download/<session_id>/<format>", methods=["GET"])
def download(session_id: str, format: str):
    if session_id not in SESSIONS:
        return jsonify({"error": "Invalid or expired session"}), 400

    session = SESSIONS[session_id]
    cleaned_df      = session.get("cleaned_df", session["df"])
    analysis_report = session.get("analysis_report", {})
    cleaning_report = session.get("cleaning_report", {"steps": []})
    base_name       = session["filename"].rsplit(".", 1)[0]
    export_dir      = app.config["EXPORT_FOLDER"]

    exporter = DataExporter(cleaned_df, analysis_report, cleaning_report)

    try:
        if format == "csv":
            out = os.path.join(export_dir, f"{session_id}_cleaned.csv")
            exporter.to_csv(out)
            return send_file(out, as_attachment=True, download_name=f"{base_name}_cleaned.csv",
                             mimetype="text/csv")

        elif format == "excel":
            out = os.path.join(export_dir, f"{session_id}_cleaned.xlsx")
            exporter.to_excel_cleaned(out)
            return send_file(out, as_attachment=True, download_name=f"{base_name}_cleaned.xlsx",
                             mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        elif format == "excel_summary":
            out = os.path.join(export_dir, f"{session_id}_summary.xlsx")
            exporter.to_excel_summary(out)
            return send_file(out, as_attachment=True, download_name=f"{base_name}_summary_report.xlsx",
                             mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        elif format == "pdf":
            out = os.path.join(export_dir, f"{session_id}_report.pdf")
            exporter.to_pdf(out)
            return send_file(out, as_attachment=True, download_name=f"{base_name}_report.pdf",
                             mimetype="application/pdf")

        else:
            return jsonify({"error": f"Unknown format: {format}"}), 400

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# --------------------------------------------------------------------------
# Health check
# --------------------------------------------------------------------------
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "sessions": len(SESSIONS)})


# --------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
