import mimetypes

from flask import Flask, render_template

# Windows can report a different type for SVG files, which browsers refuse to show.
mimetypes.add_type("image/svg+xml", ".svg")


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def home():
        return render_template("home.html")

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
