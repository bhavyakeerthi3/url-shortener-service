"""Flask API for a production-minded URL shortener."""

import os
import time
from urllib.parse import urlparse

from flask import Flask, jsonify, redirect, request

from database import find_by_long_url, get_stats, get_url, init_db, save_url
from shortener import generate_short_code

DEFAULT_DB_PATH = "urls.db"
MAX_COLLISION_RETRIES = 20


def is_valid_url(url: str) -> bool:
    """Accept only absolute HTTP(S) URLs with a network location."""
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def create_app(db_path: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or os.getenv("URL_SHORTENER_DB", DEFAULT_DB_PATH)
    init_db(app.config["DB_PATH"])

    @app.route("/shorten", methods=["POST"])
    def shorten():
        data = request.get_json(silent=True) or {}
        long_url = str(data.get("long_url", "")).strip()

        if not long_url:
            return jsonify({"error": "Missing long_url in request body"}), 400

        if not is_valid_url(long_url):
            return jsonify({"error": "URL must be an absolute http:// or https:// URL"}), 400

        existing = find_by_long_url(long_url, app.config["DB_PATH"])
        if existing:
            return jsonify({
                "short_code": existing["short_code"],
                "short_url": f"{request.host_url}{existing['short_code']}",
                "long_url": existing["long_url"],
                "reused": True
            }), 200

        for salt in range(MAX_COLLISION_RETRIES):
            short_code = generate_short_code(long_url, salt=salt)
            if save_url(short_code, long_url, app.config["DB_PATH"]):
                return jsonify({
                    "short_code": short_code,
                    "short_url": f"{request.host_url}{short_code}",
                    "long_url": long_url,
                    "reused": False
                }), 201

        return jsonify({"error": "Unable to allocate a unique short code"}), 503

    @app.route("/<short_code>", methods=["GET"])
    def redirect_url(short_code):
        long_url = get_url(short_code, app.config["DB_PATH"])

        if not long_url:
            return jsonify({"error": f"Short code '{short_code}' not found"}), 404

        return redirect(long_url, code=302)

    @app.route("/stats/<short_code>", methods=["GET"])
    def stats(short_code):
        result = get_stats(short_code, app.config["DB_PATH"])
        if not result:
            return jsonify({"error": "Short code not found"}), 404

        return jsonify(result), 200

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "timestamp": time.time()}), 200

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
