"""Shared test setup.

Real password hashes (werkzeug's default, scrypt) are slow on purpose: about
75 ms each, and most tests create several users before they start. The tests
only need hashes that work, so they use a one-round hash instead, which took the
suite from about 50 s to about 4 s. The website itself is unchanged; a test marked
`real_password_hashes` keeps the real hashing and checks the site stores scrypt.
"""

import functools

import pytest
from werkzeug.security import generate_password_hash

FAST_HASH = functools.partial(generate_password_hash, method="pbkdf2:sha256:1")

# Every module that imported generate_password_hash by name.
HASHING_MODULES = ("silvercare.auth", "silvercare.my_account", "silvercare.password_help", "seed_demo", "test_auth")


@pytest.fixture(autouse=True)
def fast_password_hashes(request, monkeypatch):
    if request.node.get_closest_marker("real_password_hashes"):
        return
    for module in HASHING_MODULES:
        monkeypatch.setattr(f"{module}.generate_password_hash", FAST_HASH)
