"""Connection to the Azure SQL database.

Sign-in is Microsoft Entra only: the server has no SQL passwords. On App
Service the app uses its managed identity; when the owner runs the seed script
they use their own `az login`. This module never handles a password.

The SQL driver is imported only when a connection is opened, so the rest of the
app and its tests run without one. Which driver (and its sign-in options) works
on App Service is still to be proven (stage 2 plan, Task 0).
"""

import os
import re
import threading
import time
from pathlib import Path

SCHEMA_FILE = Path(__file__).with_name("schema.sql")
GRANTS_FILE = Path(__file__).with_name("grants.sql")

# Entra sign-in modes the app allows. Anything else is refused.
ALLOWED_AUTH = {
    "ActiveDirectoryDefault": "the owner's az login, for the seed script",
    "ActiveDirectoryMSI": "the app's managed identity, for the live site",
}
SERVER_PATTERN = re.compile(r"^[a-z0-9-]+\.database\.windows\.net$")
DATABASE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

# Azure SQL errors that mean "the free database is waking up or busy".
LOGIN_TIMEOUT_SECONDS = 60
WAKE_UP_CODES = ("40613", "40197", "40501", "49918", "49919", "49920")
# The SQL driver's message often has no number, only these words. A login that
# times out ("TCP Provider: Timeout error [258]") is what our own short web
# timeout produces while a paused database is still waking up.
WAKE_UP_PHRASES = (
    "is not currently available",
    "Please retry the connection later",
    "Timeout error [258]",
)


class ConfigError(Exception):
    """A required setting is missing or not allowed."""


class DatabaseUnavailable(Exception):
    """The free database is paused or busy and did not wake in time."""


def connection_string(environ=None) -> str:
    environ = os.environ if environ is None else environ
    server = environ.get("SILVERCARE_SQL_SERVER", "")
    database = environ.get("SILVERCARE_SQL_DATABASE", "")
    auth = environ.get("SILVERCARE_SQL_AUTH", "ActiveDirectoryMSI")
    if not SERVER_PATTERN.fullmatch(server):
        raise ConfigError("SILVERCARE_SQL_SERVER must look like name.database.windows.net")
    if not DATABASE_PATTERN.fullmatch(database):
        raise ConfigError("SILVERCARE_SQL_DATABASE has characters that are not allowed")
    if auth not in ALLOWED_AUTH:
        raise ConfigError(f"SILVERCARE_SQL_AUTH must be one of: {', '.join(ALLOWED_AUTH)}")
    return (
        f"Server=tcp:{server},1433;Database={database};Authentication={auth};"
        "Encrypt=yes;TrustServerCertificate=no"
    )


def _open(conn_str, login_timeout=LOGIN_TIMEOUT_SECONDS):
    import mssql_python

    # The driver takes the login timeout as an argument, not in the string.
    return mssql_python.connect(conn_str, timeout=login_timeout)


class ConnectTimeout(Exception):
    """One connection attempt ran past its hard deadline (the driver hung)."""


# The driver's own login timeout is not always obeyed while a paused database wakes: one
# attempt was seen hanging past gunicorn's 30 seconds. The hard deadline is a little
# longer than the driver's, so the driver's own answer wins when it does behave.
HARD_DEADLINE_GRACE_SECONDS = 2


def _open_within(conn_str, login_timeout, deadline, open_connection=_open):
    """Try once; give up after `deadline` seconds even if the driver never returns."""
    outcome = {}
    lock = threading.Lock()

    def attempt():
        try:
            conn = open_connection(conn_str, login_timeout)
        except Exception as error:  # noqa: BLE001  (handed to the caller below)
            outcome["error"] = error
            return
        with lock:
            if outcome.get("abandoned"):
                conn.close()  # too late for anyone to use it
            else:
                outcome["conn"] = conn

    worker = threading.Thread(target=attempt, daemon=True)
    worker.start()
    worker.join(deadline)
    with lock:
        if "conn" in outcome:
            return outcome["conn"]
        if "error" not in outcome:
            outcome["abandoned"] = True
            raise ConnectTimeout(f"no answer from the database after {deadline} seconds")
    raise outcome["error"]


def opener(login_timeout, open_connection=_open):
    """An `open_connection` for `connect` that gives up on one attempt after this long."""
    deadline = login_timeout + HARD_DEADLINE_GRACE_SECONDS
    return lambda conn_str: _open_within(conn_str, login_timeout, deadline, open_connection)


def _is_waking(error) -> bool:
    if isinstance(error, ConnectTimeout):
        return True
    text = str(error)
    return any(code in text for code in WAKE_UP_CODES) or any(
        phrase in text for phrase in WAKE_UP_PHRASES
    )


def connect(environ=None, open_connection=_open, attempts=12, delay_seconds=10, sleep=time.sleep):
    """Open a connection, waiting for a paused free database to wake up."""
    conn_str = connection_string(environ)
    for attempt in range(1, attempts + 1):
        try:
            return open_connection(conn_str)
        except Exception as error:
            if not _is_waking(error):
                raise
            if attempt == attempts:
                raise DatabaseUnavailable(str(error)) from error
            sleep(delay_seconds)
    raise AssertionError("unreachable")


def _statements(path: Path) -> list[str]:
    """Split a .sql file on lines that hold only GO, dropping comment lines."""
    blocks = re.split(r"^GO\s*$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
    statements = []
    for block in blocks:
        lines = [line for line in block.splitlines() if not line.strip().startswith("--")]
        statement = "\n".join(lines).strip()
        if statement:
            statements.append(statement)
    return statements


def schema_statements() -> list[str]:
    return _statements(SCHEMA_FILE)


def grants_statements() -> list[str]:
    return _statements(GRANTS_FILE)


def _run_all(conn, statements) -> None:
    cursor = conn.cursor()
    for statement in statements:
        cursor.execute(statement)
    conn.commit()


def apply_schema(conn) -> None:
    _run_all(conn, schema_statements())


def apply_grants(conn) -> None:
    """Create the website's database role. Run by the administrator, never by the website."""
    _run_all(conn, grants_statements())
