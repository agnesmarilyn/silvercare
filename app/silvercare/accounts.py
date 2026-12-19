"""Accounts: the rules for names and passwords, and the SQL behind them.

Every query sends values as parameters, never inside the SQL text. Times are
UTC without a time zone, as in the database.
"""

import re
import unicodedata

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_.-]{3,50}")
MIN_PASSWORD_LENGTH = 12
# Hashing a huge password costs real time, so refuse it before hashing.
MAX_PASSWORD_LENGTH = 128
MAX_DISPLAY_NAME_LENGTH = 100
# Invisible marks that change how letters join in some scripts, so a name may hold them.
JOINING_MARKS = "\u200c\u200d"

# The English for each problem. The keys are also in translations.json, so the account
# page can show them in every language.
MESSAGES = {
    "nameNeeded": f"Enter your name, up to {MAX_DISPLAY_NAME_LENGTH} characters.",
    "nameNotAllowed": "Your name has characters that are not allowed.",
    "passwordLength": (
        f"The password must be {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters."
    ),
    "passwordSame": "The password must not be the same as the username.",
}

# What the database gives a new account (see schema.sql).
FIRST_SESSION_VERSION = 1

COLUMNS = (
    "id, username, display_name, password_hash, role, failed_attempts, locked_until, "
    "session_version, reset_code_hash, reset_code_expires_at, reset_code_tries, "
    # How many messages the senior has not read: one more column on the lookup every page
    # already does, so showing it opens no extra connection.
    "(SELECT COUNT(*) FROM messages m WHERE m.senior_id = users.id AND m.read_at IS NULL)"
)
USER_KEYS = (
    "id",
    "username",
    "display_name",
    "password_hash",
    "role",
    "failed_attempts",
    "locked_until",
    "session_version",
    "reset_code_hash",
    "reset_code_expires_at",
    "reset_code_tries",
    "unread_messages",
)
# Tries allowed for one one-time code; the sixth is refused whatever it is.
MAX_CODE_TRIES = 5
# Azure SQL error numbers for "that value is already there".
DUPLICATE_MARKERS = ("2627", "2601", "UNIQUE KEY", "duplicate key")


class DuplicateUsername(Exception):
    """The username is already taken."""


def remove_invisible(text: str, keep: str = "") -> str:
    """Drop invisible formatting marks, which come along when text is pasted."""
    return "".join(c for c in text if c in keep or unicodedata.category(c) != "Cf")


def clean_name(typed: str) -> str:
    """A typed name with every kind of space made ordinary and no stray invisible marks."""
    spaced = "".join(" " if unicodedata.category(c) == "Zs" else c for c in typed)
    return remove_invisible(spaced, keep=JOINING_MARKS).strip(" " + JOINING_MARKS)


def name_problem(display_name: str) -> str | None:
    """What is wrong with a name, as a key of MESSAGES, or None."""
    # NVARCHAR counts an emoji or a rare Chinese character as two.
    length = len(display_name.encode("utf-16-le", "surrogatepass")) // 2
    if not 1 <= length <= MAX_DISPLAY_NAME_LENGTH:
        return "nameNeeded"
    if not display_name.translate(dict.fromkeys(map(ord, JOINING_MARKS))).isprintable():
        return "nameNotAllowed"
    return None


def password_problem(password: str, username: str) -> str | None:
    """What is wrong with a new password, as a key of MESSAGES, or None."""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        return "passwordLength"
    if password.casefold() == username.casefold():
        return "passwordSame"
    return None


def check_new_account(username: str, display_name: str, password: str) -> list[str]:
    """Return what is wrong with a new account's details, in plain words."""
    problems = []
    if not USERNAME_PATTERN.fullmatch(username):
        problems.append(
            "The username must be 3 to 50 letters, numbers, dots, dashes or underscores."
        )
    keys = (name_problem(display_name), password_problem(password, username))
    return problems + [MESSAGES[key] for key in keys if key]


def _user(row):
    return None if row is None else dict(zip(USER_KEYS, row, strict=True))


class SqlUserStore:
    """Reads and writes the users table. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def _run(self, sql, params=(), *, fetch=False, commit=False):
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, params)
            row = cursor.fetchone() if fetch else None
            if commit:
                connection.commit()
            return row
        finally:
            connection.close()

    def get_by_username(self, username):
        return _user(
            self._run(f"SELECT {COLUMNS} FROM users WHERE username = ?", (username,), fetch=True)
        )

    def get_by_id(self, user_id):
        return _user(
            self._run(f"SELECT {COLUMNS} FROM users WHERE id = ?", (user_id,), fetch=True)
        )

    def create(self, username, display_name, password_hash):
        """Add a Senior. The role is fixed here so no form can choose it."""
        try:
            row = self._run(
                "INSERT INTO users (username, display_name, password_hash, role) "
                "OUTPUT INSERTED.id VALUES (?, ?, ?, 'Senior')",
                (username, display_name, password_hash),
                fetch=True,
                commit=True,
            )
        except Exception as error:
            if any(marker in str(error) for marker in DUPLICATE_MARKERS):
                raise DuplicateUsername(username) from error
            raise
        return row[0]

    def increment_failures(self, user_id):
        """Count one failed sign-in in a single statement, so parallel guesses all count."""
        row = self._run(
            "UPDATE users SET failed_attempts = failed_attempts + 1 "
            "OUTPUT INSERTED.failed_attempts WHERE id = ?",
            (user_id,),
            fetch=True,
            commit=True,
        )
        return row[0]

    def lock(self, user_id, until):
        self._run(
            "UPDATE users SET locked_until = ? WHERE id = ?", (until, user_id), commit=True
        )

    def reset_failures(self, user_id):
        self._run(
            "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
            (user_id,),
            commit=True,
        )

    def change_password(self, user_id, password_hash):
        """Set a senior's new password and clear any lock. Returns the new session number,
        which signs out every device still holding the old one, or None if not a senior."""
        row = self._run(
            "UPDATE users SET password_hash = ?, session_version = session_version + 1, "
            "failed_attempts = 0, locked_until = NULL "
            "OUTPUT INSERTED.session_version WHERE id = ? AND role = 'Senior'",
            (password_hash, user_id),
            fetch=True,
            commit=True,
        )
        return None if row is None else row[0]

    def give_reset_code(self, user_id, code_hash, expires_at):
        """Store a hash of a new one-time code for a senior, replacing any old one.
        False when this is not a senior, so a code can never be made for an administrator."""
        row = self._run(
            "UPDATE users SET reset_code_hash = ?, reset_code_expires_at = ?, reset_code_tries = 0 "
            "OUTPUT INSERTED.id WHERE id = ? AND role = 'Senior'",
            (code_hash, expires_at, user_id),
            fetch=True,
            commit=True,
        )
        return row is not None

    def count_reset_try(self, user_id):
        """Count one try and return how many there now are, in a single statement.

        A try is counted before the code is checked, so guesses made at the same moment
        each get their own number and the ones past the limit are refused."""
        row = self._run(
            "UPDATE users SET reset_code_tries = reset_code_tries + 1 "
            "OUTPUT INSERTED.reset_code_tries WHERE id = ?",
            (user_id,),
            fetch=True,
            commit=True,
        )
        return row[0]

    def use_reset_code(self, user_id, code_hash, password_hash, now):
        """Set the new password if this exact code is still unused, unexpired and not tried out.

        One statement checks and changes together, so a code works once however many
        requests arrive. Like change_password it signs out every device and clears any
        lock. Returns the new session number, or None when nothing changed."""
        row = self._run(
            "UPDATE users SET password_hash = ?, session_version = session_version + 1, "
            "failed_attempts = 0, locked_until = NULL, reset_code_hash = NULL, "
            "reset_code_expires_at = NULL, reset_code_tries = 0 "
            "OUTPUT INSERTED.session_version "
            "WHERE id = ? AND role = 'Senior' AND reset_code_hash = ? "
            f"AND reset_code_expires_at > ? AND reset_code_tries <= {MAX_CODE_TRIES}",
            (password_hash, user_id, code_hash, now),
            fetch=True,
            commit=True,
        )
        return None if row is None else row[0]

    def add_audit_event(self, actor_id, action, record):
        """Note what happened and to which record. Never put secrets or typed text here."""
        self._run(
            "INSERT INTO audit_events (actor_id, action, record) VALUES (?, ?, ?)",
            (actor_id, action, record),
            commit=True,
        )
