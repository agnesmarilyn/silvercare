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
        return render_template("not_found.html"), 404

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return app
