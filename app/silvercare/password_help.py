"""Password help: a senior who forgot their password uses a one-time code from staff.

Staff give the code (see admin_pages.py) after checking who they are speaking to. It has
eight digits, works once, ends after 15 minutes or five wrong tries, and only a hash of
it is stored. This page gives the same answer for an unknown name, a wrong code and an
expired code. Nothing typed here goes in a log or in the activity log.
"""

import re
import secrets
import unicodedata

from flask import Blueprint, current_app, redirect, render_template, request
from werkzeug.security import check_password_hash, generate_password_hash

from silvercare import auth
from silvercare.accounts import MAX_CODE_TRIES, MESSAGES, password_problem

CODE_MINUTES = 15
CODE_DIGITS = 8
SAME_ANSWER = (
    "That did not work. Check the username and the code, or ask the care centre for a new code."
)
NOT_THE_SAME = "The two new passwords do not match."

# Checked when no code can match, so a missing code takes as long as a wrong one.
DUMMY_HASH = generate_password_hash("00000000")
EMPTY_FORM = {"username": ""}

bp = Blueprint("password_help", __name__)
bp.before_request(auth.guard)
bp.after_request(auth.no_cache)


def make_code() -> str:
    """A random eight-digit code, with leading zeros kept."""
    return f"{secrets.randbelow(10**CODE_DIGITS):0{CODE_DIGITS}d}"


def hash_code(code: str) -> str:
    """Slow on purpose: there are only a hundred million codes."""
    return generate_password_hash(code)


def show_code(code: str) -> str:
    return f"{code[:4]} {code[4:]}"


def read_code(text: str) -> str:
    """The typed code with spaces and wide digits made ordinary."""
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", text))


def _page(problems, username, status=200):
    html = render_template(
        "auth/forgot.html", csrf_token=auth.csrf_token(), problems=problems, username=username
    )
    return html, status


@bp.get("/forgot")
def forgot():
    return _page([], "")


@bp.post("/forgot")
def use_code():
    store = current_app.config["STORE"]
    username = request.form.get("username", "").strip()
    code = read_code(request.form.get("code", ""))
    password = request.form.get("new_password", "")
    again = request.form.get("new_password_again", "")

    # The new password is checked first, so a typing slip does not use up a try.
    if problem := password_problem(password, username):
        return _page([MESSAGES[problem]], username, 400)
    if password != again:
        return _page([NOT_THE_SAME], username, 400)

    user = store.get_by_username(username) if username else None
    now = auth._now()
    live = (
        user is not None
        and user["role"] == "Senior"
        and user["reset_code_hash"]
        and user["reset_code_expires_at"]
        and user["reset_code_expires_at"] > now
        and user["reset_code_tries"] < MAX_CODE_TRIES + 1
    )
    # Count the try first, then check the code, so parallel guesses cannot beat the limit.
    tries = store.count_reset_try(user["id"]) if live else 0
    if live and tries > MAX_CODE_TRIES:
        live = False
    stored = user["reset_code_hash"] if live else DUMMY_HASH
    right = len(code) == CODE_DIGITS and check_password_hash(stored, code)
    if live and right:
        if store.use_reset_code(user["id"], stored, generate_password_hash(password), now) is not None:
            auth._audit(user["id"], "reset_code_used")
            return redirect("/login?reset=1")
    elif live:
        auth._audit(user["id"], "reset_code_failed")
    return _page([SAME_ANSWER], username, 400)
