"""Main Flask web application for Secure Apportionment System"""

import os

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from src.apportionment import huntington_hill as allocate_seats
from src.apportionment import parse_shares
from src.logging_setup import logger
from src.validators import validate_csv_data, validate_seats_allocation

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB max


def _safe_filename(name: str | None) -> str:
    return (name or "").replace("\r", "").replace("\n", "")


@app.route("/")
def index():
    """Home page"""
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    """Handle CSV upload and process data"""
    try:
        file = request.files.get("file")
        if not file:
            return jsonify({"error": "No file uploaded"}), 400

        raw_seats = request.form.get("seats")
        if raw_seats is None or str(raw_seats).strip() == "":
            return jsonify({"error": "Total seats not specified"}), 400
        try:
            total_seats = int(str(raw_seats).strip())
        except ValueError:
            return jsonify({"error": "Total seats must be a positive integer."}), 400

        logger.info(
            "Processing file: %s with %s seats",
            _safe_filename(file.filename),
            total_seats,
        )

        try:
            text = file.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            return jsonify({"error": "CSV must be UTF-8."}), 400

        try:
            vote_data = parse_shares(text)
        except ValueError as exc:
            logger.warning("CSV rejected: %s", exc)
            return jsonify({"error": str(exc)}), 400

        is_valid, msg = validate_csv_data(vote_data)
        if not is_valid:
            logger.warning("Validation failed: %s", msg)
            return jsonify({"error": msg}), 400

        positive_parties = sum(1 for votes in vote_data.values() if votes > 0)
        is_valid, msg = validate_seats_allocation(total_seats, positive_parties)
        if not is_valid:
            logger.warning("Seat check failed: %s", msg)
            return jsonify({"error": msg}), 400

        try:
            results = allocate_seats(vote_data, total_seats)
        except ValueError as exc:
            logger.warning("Allocation rejected: %s", exc)
            return jsonify({"error": str(exc)}), 400

        logger.info("Allocation successful: %s", results)
        return jsonify({"success": True, "results": results, "votes": vote_data})

    except HTTPException:
        raise
    except Exception:
        logger.exception("Error processing upload")
        return jsonify({"error": "Server error"}), 500


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": "File is too large (max 10MB)."}), 413


@app.route("/api/info")
def info():
    """Get system information"""
    return jsonify(
        {
            "name": "Secure Parliamentary Apportionment System",
            "version": "1.0.0",
            "method": "Huntington-Hill",
            "encryption": "AES-256-GCM",
        }
    )


if __name__ == "__main__":
    logger.info("Starting Flask application...")
    debug = os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    app.run(debug=debug, host="127.0.0.1", port=5000)
