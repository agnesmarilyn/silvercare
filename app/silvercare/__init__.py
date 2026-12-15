import json
import mimetypes
from pathlib import Path

from flask import Flask, render_template
from jinja2 import StrictUndefined

# Windows can report a different type for SVG files, which browsers refuse to show.
mimetypes.add_type("image/svg+xml", ".svg")

TRANSLATIONS_FILE = Path(__file__).with_name("translations.json")


def create_app() -> Flask:
    app = Flask(__name__)
    app.jinja_env.undefined = StrictUndefined
    translations = json.loads(TRANSLATIONS_FILE.read_text(encoding="utf-8"))

    @app.get("/")
    def home():
        return render_template("home.html", translations=translations)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("not_found.html", translations=translations), 404

    @app.after_request
    def add_security_headers(response):
        # Only this site's own files may load, so injected code cannot run.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Browsers ignore this over plain HTTP, so local testing is unaffected.
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        return response

    return app
