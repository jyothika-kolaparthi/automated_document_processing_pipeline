"""
Flask Web Application for the Document Processing Pipeline.
Provides UI for uploading documents, viewing results, and configuring validation.
"""

import json
import logging
import os
import re
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from werkzeug.utils import secure_filename

from pipeline.pipeline import process_document
from config import (
    SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_PDF_EXTENSIONS,
    OUTPUT_DIR, UPLOAD_DIR, VALIDATION_RULES,
)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "pipeline-secret-key-change-me")

ALLOWED_EXTENSIONS = {ext.lstrip(".") for ext in (SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_PDF_EXTENSIONS)}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-20s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("app")


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _parse_custom_rules(form) -> dict | None:
    """Parse custom validation rules from the upload form."""
    custom = {}

    # --- Name rules ---
    name_rules = {}
    if form.get("name_required") is not None:
        name_rules["required"] = form.get("name_required") == "on"
    if form.get("name_min_length"):
        try:
            name_rules["min_length"] = int(form["name_min_length"])
        except ValueError:
            pass
    if form.get("name_max_length"):
        try:
            name_rules["max_length"] = int(form["name_max_length"])
        except ValueError:
            pass
    if name_rules:
        custom["name"] = name_rules

    # --- Amount rules ---
    amount_rules = {}
    if form.get("amount_required") is not None:
        amount_rules["required"] = form.get("amount_required") == "on"
    if form.get("amount_min_value"):
        try:
            amount_rules["min_value"] = float(form["amount_min_value"])
        except ValueError:
            pass
    if form.get("amount_max_value"):
        try:
            amount_rules["max_value"] = float(form["amount_max_value"])
        except ValueError:
            pass
    if amount_rules:
        custom["amount"] = amount_rules

    # --- Date rules ---
    date_rules = {}
    if form.get("date_required") is not None:
        date_rules["required"] = form.get("date_required") == "on"
    if form.get("date_allow_future") is not None:
        date_rules["allow_future"] = form.get("date_allow_future") == "on"
    if form.get("date_max_age_years"):
        try:
            date_rules["max_age_years"] = int(form["date_max_age_years"])
        except ValueError:
            pass
    if date_rules:
        custom["date"] = date_rules

    # --- ID rules ---
    id_rules = {}
    if form.get("id_required") is not None:
        id_rules["required"] = form.get("id_required") == "on"
    if form.get("id_min_length"):
        try:
            id_rules["min_length"] = int(form["id_min_length"])
        except ValueError:
            pass
    if form.get("id_max_length"):
        try:
            id_rules["max_length"] = int(form["id_max_length"])
        except ValueError:
            pass
    if id_rules:
        custom["id"] = id_rules

    return custom if custom else None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    """Upload page with dynamic validation configuration."""
    from pipeline.email_notifier import RECEIVER_EMAIL
    return render_template(
        "upload.html",
        defaults=VALIDATION_RULES,
        email_recipient=RECEIVER_EMAIL,
    )


@app.route("/upload", methods=["POST"])
def upload():
    """Handle file upload and run the pipeline."""
    if "file" not in request.files:
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    file = request.files["file"]
    if file.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash(f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}", "error")
        return redirect(url_for("index"))

    # Save uploaded file
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = secure_filename(file.filename)
    # Add timestamp to avoid collisions
    stem, ext = os.path.splitext(filename)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_filename = f"{stem}_{ts}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    file.save(file_path)

    logger.info(f"File uploaded: {unique_filename}")

    # Parse custom validation rules from form
    use_custom = request.form.get("use_custom_validation") == "on"
    custom_rules = _parse_custom_rules(request.form) if use_custom else None

    # Get recipient email from form
    recipient_email = request.form.get("recipient_email", "").strip() or None

    # Run pipeline
    try:
        result = process_document(file_path, OUTPUT_DIR, validation_rules=custom_rules, recipient_email=recipient_email)
        return render_template("result.html", result=result, filename=unique_filename)
    except Exception as e:
        logger.error(f"Pipeline error: {e}")
        return redirect(url_for("index"))


@app.route("/results", methods=["GET"])
def results():
    """List all processed results."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    result_files = sorted(
        [f for f in os.listdir(OUTPUT_DIR) if f.endswith("_output.json")],
        reverse=True,
    )
    results_data = []
    for rf in result_files:
        try:
            with open(os.path.join(OUTPUT_DIR, rf)) as f:
                data = json.load(f)
                results_data.append(data)
        except (json.JSONDecodeError, IOError):
            pass

    return render_template("results_list.html", results=results_data)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    app.run(debug=True, host="127.0.0.1", port=5000)

