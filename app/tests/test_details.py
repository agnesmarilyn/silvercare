"""The rules for phone numbers and contacts, and the SQL the details store sends."""

import pytest

from silvercare.accounts import (
    MESSAGES,
    check_new_account,
    clean_name,
    name_problem,
    password_problem,
)
from silvercare.details import SqlDetailsStore, contact_problem, read_phone, show_phone

EMPTY = {
    "phone": None,
    "needs": set(),
    "contact_name": None,
    "contact_relationship": None,
    "contact_phone": None,
}


@pytest.mark.parametrize(
    "typed, stored",
    [
        ("", ""),
        ("   ", ""),
        ("30000001", "30000001"),
        ("3000 0001", "30000001"),
        ("+65 3000 0001", "30000001"),
        ("+6580000001", "80000001"),
        ("65000001", "65000001"),  # starts with 65, but is a full number
        ("３０００\u00a0０００１", "30000001"),  # a Chinese keyboard and a non-breaking space
        ("\u202d+65 3000 0001\u202c", "30000001"),  # copied from a phone's contact list
        ("3000\u200b0001", "30000001"),
        ("\u200b", ""),
        ("6530000001", None),
        ("20000001", None),
        ("3000001", None),
        ("300000011", None),
        ("3000-0001", None),
        ("+65", None),
        ("call me", None),
    ],
)
def test_read_phone(typed, stored):
    assert read_phone(typed) == stored


def test_a_phone_number_is_shown_in_two_groups():
    assert show_phone("30000001") == "3000 0001"


@pytest.mark.parametrize(
    "name, relationship, phone, problem",
    [
        ("", "", "", None),
        ("Anna Tan", "daughter", "3000 0001", None),
        ("Anna Tan", "", "", "contactNeedsAll"),
        ("", "daughter", "", "contactNeedsAll"),
        ("", "", "30000001", "contactNeedsAll"),
        ("A" * 101, "son", "30000001", "contactNameNotValid"),
        ("\U00020bb7" * 60, "son", "30000001", "contactNameNotValid"),
        ("Anna\x00", "son", "30000001", "contactNameNotAllowed"),
        ("Anna Tan", "doctor", "30000001", "relationshipNotValid"),
        ("Anna Tan", "son", "123", "phoneNotValid"),
    ],
)
def test_contact_problem(name, relationship, phone, problem):
    assert contact_problem(name, relationship, phone) == problem


# --- the name and password rules, shared with registration ---------------------------------------


@pytest.mark.parametrize(
    "name, problem",
    [
        ("Rani", None),
        ("", "nameNeeded"),
        ("A" * 100, None),
        ("A" * 101, "nameNeeded"),
        # The database counts each of these rare characters as two.
        ("\U00020bb7" * 50, None),
        ("\U00020bb7" * 51, "nameNeeded"),
        ("க்\u200cஷ", None),  # a joining mark that some scripts need
        ("Rani\x00", "nameNotAllowed"),
    ],
)
def test_name_problem(name, problem):
    assert name_problem(name) == problem


@pytest.mark.parametrize(
    "typed, cleaned",
    [
        (" Rani Devi ", "Rani Devi"),
        ("陈\u3000美玲", "陈 美玲"),  # the wide space of a Chinese keyboard
        ("Tan\u00a0Mei\u00a0Ling", "Tan Mei Ling"),  # pasted from a web page
        ("\u202dAnna Tan\u202c", "Anna Tan"),
        ("க்\u200cஷ", "க்\u200cஷ"),
        ("\u200d\u200b", ""),  # nothing anyone could see
        ("Rani\x00", "Rani\x00"),  # still there, so it is refused
    ],
)
def test_clean_name(typed, cleaned):
    assert clean_name(typed) == cleaned


@pytest.mark.parametrize(
    "password, problem",
    [
        ("a" * 12, None),
        ("a" * 128, None),
        ("a" * 11, "passwordLength"),
        ("a" * 129, "passwordLength"),
        ("Rani.Devi.1960", "passwordSame"),
    ],
)
def test_password_problem(password, problem):
    assert password_problem(password, "rani.devi.1960") == problem


def test_registration_says_the_same_sentences():
    assert check_new_account("rani", "", "short") == [
        MESSAGES["nameNeeded"],
        MESSAGES["passwordLength"],
    ]
    assert MESSAGES == {
        "nameNeeded": "Enter your name, up to 100 characters.",
        "nameNotAllowed": "Your name has characters that are not allowed.",
        "passwordLength": "The password must be 12 to 128 characters.",
        "passwordSame": "The password must not be the same as the username.",
    }


# --- the SQL the store sends ---------------------------------------------------------------------


class Cursor:
    """Records each statement. `row` answers every SELECT; `changed` is the UPDATE's row count."""

    def __init__(self, row=(1,), changed=1):
        self.calls = []
        self.row = row
        self.rowcount = changed

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))

    def fetchone(self):
        return self.row


class Connection:
    def __init__(self, cursor):
        self.cursor_ = cursor
        self.commits = 0
        self.closed = False

    def cursor(self):
        return self.cursor_

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


def details_store(**options):
    connection = Connection(Cursor(**options))
    return SqlDetailsStore(lambda: connection), connection


def save_details(store):
    return store.save_details(7, "Rani", "30000001", {"hearing"})


def save_contact(store):
    return store.save_contact(7, "Anna", "daughter", "30000002")


@pytest.mark.parametrize("save", [save_details, save_contact])
def test_saving_locks_the_seniors_own_account_row_first(save):
    store, connection = details_store()
    assert save(store) is True
    assert connection.cursor_.calls[0] == (
        "SELECT id FROM users WITH (UPDLOCK) WHERE id = ? AND role = 'Senior'",
        (7,),
    )
    assert connection.closed


@pytest.mark.parametrize("save", [save_details, save_contact])
def test_saving_for_someone_who_is_not_a_senior_changes_nothing(save):
    store, connection = details_store(row=None)
    assert save(store) is False
    assert len(connection.cursor_.calls) == 1
    assert connection.commits == 0
    assert connection.closed


@pytest.mark.parametrize("save", [save_details, save_contact])
def test_a_first_save_adds_a_row_and_a_later_save_changes_it(save):
    def inserts(changed):
        store, connection = details_store(changed=changed)
        save(store)
        return [s for s, _ in connection.cursor_.calls if s.startswith("INSERT INTO senior_details")]

    assert len(inserts(changed=0)) == 1
    assert inserts(changed=1) == []


def test_details_and_name_are_saved_in_one_commit():
    store, connection = details_store()
    save_details(store)
    calls = connection.cursor_.calls
    name = next(c for c in calls if c[0].startswith("UPDATE users SET display_name"))
    details = next(c for c in calls if c[0].startswith("UPDATE senior_details SET"))
    assert name[1] == ("Rani", 7)
    assert details[1] == ("30000001", 0, 0, 1, 0, 7)
    assert connection.commits == 1


def test_a_first_save_puts_each_value_in_its_own_column():
    store, connection = details_store(changed=0)
    save_details(store)
    sql, params = connection.cursor_.calls[-1]
    columns = [c.strip() for c in sql.split("(")[1].split(")")[0].split(",")]
    assert dict(zip(columns, params, strict=True)) == {
        "senior_id": 7,
        "phone": "30000001",
        "needs_wheelchair": 0,
        "needs_walking": 0,
        "needs_hearing": 1,
        "needs_large_print": 0,
    }


def test_the_contact_is_saved_in_the_right_columns():
    store, connection = details_store(changed=0)
    save_contact(store)
    sql, params = connection.cursor_.calls[-1]
    columns = [c.strip() for c in sql.split("(")[1].split(")")[0].split(",")]
    assert dict(zip(columns, params, strict=True)) == {
        "senior_id": 7,
        "contact_name": "Anna",
        "contact_relationship": "daughter",
        "contact_phone": "30000002",
    }
    assert connection.commits == 1


def test_typed_values_are_parameters_never_sql_text():
    typed = "x' OR '1'='1"
    store, connection = details_store(changed=0)
    store.save_details(7, typed, None, set())
    store.save_contact(7, typed, "son", "30000002")
    assert all("OR '1'" not in sql for sql, _ in connection.cursor_.calls)
    assert any(typed in params for _, params in connection.cursor_.calls)


def test_a_senior_with_no_row_gets_empty_details():
    store, connection = details_store(row=None)
    assert store.get(7) == EMPTY
    assert connection.cursor_.calls[0][1] == (7,)
    assert connection.closed


def test_a_row_becomes_details():
    store, _ = details_store(row=("30000001", True, False, False, True, "Anna", "daughter", "30000002"))
    assert store.get(7) == {
        "phone": "30000001",
        "needs": {"wheelchair", "large_print"},
        "contact_name": "Anna",
        "contact_relationship": "daughter",
        "contact_phone": "30000002",
    }
