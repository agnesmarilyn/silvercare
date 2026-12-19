"""Your account: a senior sees and changes their own details and emergency contact.

The senior is always the signed-in one. Nothing in an address or a form can name
another person. The activity log notes that something changed, never the value.
"""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from silvercare import auth
from silvercare.accounts import name_problem
from silvercare.auth import current_user, login_required
from silvercare.details import NEEDS, contact_problem, read_phone, show_phone

# What each stored value is called in translations.json.
NEED_LABELS = {
    "wheelchair": "needWheelchair",
    "walking": "needWalking",
    "hearing": "needHearing",
    "large_print": "needLargePrint",
}
RELATIONSHIP_LABELS = {
    "son": "relSon",
    "daughter": "daughter",
    "spouse": "relSpouse",
    "friend": "relFriend",
    "other": "relOther",
}

bp = Blueprint("my_account", __name__)
# The same rules as the sign-in pages: unavailable without a key, a token on every
# form, and never kept in the browser's cache.
bp.before_request(auth.guard)
bp.after_request(auth.no_cache)


def _senior():
    user = current_user()
    if user["role"] != "Senior":
        abort(404)
    return user


def _details():
    return current_app.config["DETAILS_STORE"]


def _typed(name):
    return request.form.get(name, "").strip()


def _form_page(template, user, problems=(), **values):
    html = render_template(
        template, user=user, problems=problems, csrf_token=auth.csrf_token(), **values
    )
    return html, 400 if problems else 200


def _saved(user, action, message):
    current_app.config["STORE"].add_audit_event(user["id"], action, f"users/{user['id']}")
    flash(message, "key")
    return redirect(url_for("my_account.account"))


@bp.get("/account")
@login_required
def account():
    user = current_user()
    if user["role"] != "Senior":
        return render_template("auth/account.html", csrf_token=auth.csrf_token(), user=user)
    return render_template(
        "account/overview.html",
        csrf_token=auth.csrf_token(),
        user=user,
        details=_details().get(user["id"]),
        need_labels=NEED_LABELS,
        relationship_labels=RELATIONSHIP_LABELS,
        show_phone=show_phone,
    )


def _details_page(user, name, phone, needs, problems=()):
    return _form_page(
        "account/details.html",
        user,
        problems,
        name=name,
        phone=phone,
        needs=needs,
        need_labels=NEED_LABELS,
    )


@bp.get("/account/details")
@login_required
def details_form():
    user = _senior()
    stored = _details().get(user["id"])
    return _details_page(
        user, user["display_name"], show_phone(stored["phone"] or "").strip(), stored["needs"]
    )


@bp.post("/account/details")
@login_required
def save_details():
    user = _senior()
    name, typed_phone = _typed("display_name"), _typed("phone")
    needs = set(request.form.getlist("needs"))
    if not needs <= set(NEEDS):
        abort(400)  # not one of our tick boxes
    phone = read_phone(typed_phone)
    problems = [p for p in (name_problem(name), "phoneNotValid" if phone is None else None) if p]
    if problems:
        return _details_page(user, name, typed_phone, needs, problems)
    if not _details().save_details(user["id"], name, phone or None, needs):
        abort(404)
    return _saved(user, "details_changed", "detailsSaved")


def _contact_page(user, name, relationship, phone, problems=()):
    return _form_page(
        "account/contact.html",
        user,
        problems,
        name=name,
        relationship=relationship,
        phone=phone,
        relationship_labels=RELATIONSHIP_LABELS,
    )


@bp.get("/account/contact")
@login_required
def contact_form():
    user = _senior()
    stored = _details().get(user["id"])
    return _contact_page(
        user,
        stored["contact_name"] or "",
        stored["contact_relationship"] or "",
        show_phone(stored["contact_phone"] or "").strip(),
    )


@bp.post("/account/contact")
@login_required
def save_contact():
    user = _senior()
    name, phone = _typed("contact_name"), _typed("contact_phone")
    relationship = _typed("contact_relationship")
    problem = contact_problem(name, relationship, phone)
    if problem:
        return _contact_page(user, name, relationship, phone, [problem])
    if not _details().save_contact(
        user["id"], name or None, relationship or None, read_phone(phone) or None
    ):
        abort(404)
    return _saved(user, "contact_changed", "contactSaved")
