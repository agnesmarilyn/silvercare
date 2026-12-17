import importlib
import time

from flask import request

mod = importlib.import_module("silvercare")
app = getattr(mod, "app", None)
if app is None:
    app = mod.create_app()

TAG = f'<script src="{app.static_url_path or "/static"}/store-icons.js?v={int(time.time())}" defer></script>'

@app.after_request
def add_store_icons(resp):
    try:
        if request.path.startswith("/grocery") and resp.mimetype == "text/html" and not resp.direct_passthrough:
            html = resp.get_data(as_text=True)
            if "store-icons.js" not in html:
                i = html.lower().rfind("</body>")
                html = (html[:i] + TAG + html[i:]) if i != -1 else (html + TAG)
                resp.set_data(html)
    except Exception as e:  # noqa: BLE001
        print("[dev_app] inject failed:", e)
    return resp
