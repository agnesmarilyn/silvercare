"""Cancelling an event and messages: the SQL each store sends.

A scripted cursor answers each read in turn and records every statement. It cannot prove how
Azure SQL locks rows, but it checks the order of statements that the locking relies on.
"""

import re
from datetime import datetime
from pathlib import Path

import pytest
from test_bookings import ScriptedConnection, ScriptedCursor
from test_bookings import sql_store as booking_store

from silvercare.activities import SqlActivityStore
from silvercare.admin import SqlAdminStore
from silvercare.bookings import CLOSED
from silvercare.messages import SqlMessageStore

NOW = datetime(2026, 12, 15, 9, 0)
LATER = datetime(2026, 12, 17, 6, 0)
EARLIER = datetime(2026, 12, 14, 6, 0)


def admin(answers, rowcount=2):
    cursor = ScriptedCursor(answers, rowcount)
    connection = ScriptedConnection(cursor)
    return SqlAdminStore(lambda: connection), cursor, connection


def messages(answers=(), rowcount=1):
    cursor = ScriptedCursor(answers, rowcount)
    connection = ScriptedConnection(cursor)
    return SqlMessageStore(lambda: connection), cursor, connection


# --- booking refuses a cancelled event ------------------------------------------------------------


def test_a_cancelled_event_cannot_be_booked():
    store, cursor, connection = booking_store([(5, LATER, datetime(2026, 12, 14))])
    assert store.book(7, 1, NOW) == CLOSED
    assert "cancelled_at" in cursor.calls[0][0]
    assert connection.events == ["rollback", "close"]


def test_find_activities_hides_cancelled_events():
    cursor = ScriptedCursor([[]])
    store = SqlActivityStore(lambda: ScriptedConnection(cursor))
    store.upcoming(NOW)
    assert "cancelled_at IS NULL" in cursor.calls[0][0]


# --- cancelling ------------------------------------------------------------------------------------


def test_cancelling_locks_the_event_then_changes_everything_in_one_transaction():
    store, cursor, connection = admin([(LATER, None)], rowcount=2)
    assert store.cancel_activity(1, "weather", NOW) == ("cancelled", 2)
    sqls = [c[0] for c in cursor.calls]
    assert "UPDLOCK" in sqls[0] and "HOLDLOCK" in sqls[0] and "FROM activities" in sqls[0]
    # messages are made from the booked rows before those rows are switched to Cancelled
    inserts = [i for i, s in enumerate(sqls) if "INSERT INTO messages" in s]
    cancels = [i for i, s in enumerate(sqls) if s.startswith("UPDATE bookings SET status = 'Cancelled'")]
    marks = [i for i, s in enumerate(sqls) if s.startswith("UPDATE activities SET cancelled_at")]
    assert len(inserts) == len(cancels) == len(marks) == 1
    assert marks[0] < inserts[0] < cancels[0]
    assert "attended = NULL" in sqls[cancels[0]]
    assert connection.events == ["commit", "close"]


def test_cancelling_sends_every_value_as_a_parameter():
    store, cursor, _ = admin([(LATER, None)])
    store.cancel_activity(1, "weather", NOW)
    for sql, params in cursor.calls:
        assert "weather" not in sql and "?" in sql
    mark = next(c for c in cursor.calls if c[0].startswith("UPDATE activities SET cancelled_at"))
    assert mark[1] == (NOW, "weather", 1)


def test_cancelling_a_missing_event_changes_nothing():
    store, cursor, connection = admin([None])
    assert store.cancel_activity(1, "weather", NOW) == ("missing", 0)
    assert len(cursor.calls) == 1 and connection.events == ["rollback", "close"]


def test_cancelling_an_event_that_has_started_changes_nothing():
    store, cursor, connection = admin([(EARLIER, None)])
    assert store.cancel_activity(1, "weather", NOW) == ("started", 0)
    assert len(cursor.calls) == 1 and connection.events == ["rollback", "close"]


def test_cancelling_twice_changes_nothing_the_second_time():
    store, cursor, connection = admin([(LATER, datetime(2026, 12, 14))])
    assert store.cancel_activity(1, "weather", NOW) == ("already", 0)
    assert len(cursor.calls) == 1 and connection.events == ["rollback", "close"]


def test_an_error_while_cancelling_rolls_everything_back():
    class Broken(ScriptedCursor):
        def execute(self, sql, params=()):
            if "INSERT INTO messages" in sql:
                raise RuntimeError("boom")
            return super().execute(sql, params)

    connection = ScriptedConnection(Broken([(LATER, None)]))
    with pytest.raises(RuntimeError):
        SqlAdminStore(lambda: connection).cancel_activity(1, "weather", NOW)
    assert connection.events == ["rollback", "close"]


def test_an_event_that_is_cancelled_cannot_be_edited():
    store, cursor, _ = admin([], rowcount=0)
    assert store.update_activity(1, "T", "P", LATER, 5) is False
    assert "cancelled_at IS NULL" in cursor.calls[0][0]


def test_the_admin_list_reads_the_cancel_columns_and_who_was_told():
    row = (1, "Craft", "Hall", LATER, 5, 0, "arts", "", 0, datetime(2026, 12, 14), "weather", 2)
    store, cursor, _ = admin([[row]])
    found = store.activities()[0]
    assert found["cancelled_at"] == datetime(2026, 12, 14) and found["cancel_reason"] == "weather"
    assert found["told"] == 2
    assert "FROM messages" in cursor.calls[0][0]


# --- messages -------------------------------------------------------------------------------------


def test_the_inbox_is_this_seniors_only_newest_first_and_sends_the_id_as_a_parameter():
    row = (4, 1, "Craft", "Hall", LATER, "weather", datetime(2026, 12, 14), None)
    store, cursor, _ = messages([[row]])
    found = store.inbox(7)
    assert found == [
        {"id": 4, "activity_id": 1, "title": "Craft", "place": "Hall", "starts_at": LATER,
         "cancel_reason": "weather", "created_at": datetime(2026, 12, 14), "read": False}
    ]
    sql, params = cursor.calls[0]
    assert "m.senior_id = ?" in sql and params == (7,)
    assert "ORDER BY m.created_at DESC" in sql


def test_a_read_message_says_so():
    row = (4, 1, "Craft", "Hall", LATER, "weather", datetime(2026, 12, 14), datetime(2026, 12, 15))
    assert messages([[row]])[0].inbox(7)[0]["read"] is True


def test_home_shows_only_unread_messages_for_events_that_have_not_passed():
    store, cursor, _ = messages([[]])
    store.for_home(7, NOW, 3)
    sql, params = cursor.calls[0]
    assert "m.read_at IS NULL" in sql and "m.senior_id = ?" in sql and "starts_at >= ?" in sql
    assert "TOP 3" in sql and params == (7, NOW)


def test_marking_read_is_for_this_senior_and_this_message_only_and_only_once():
    store, cursor, connection = messages(rowcount=1)
    assert store.mark_read(7, 4, NOW) is True
    sql, params = cursor.calls[0]
    assert "id = ? AND senior_id = ? AND read_at IS NULL" in sql and params == (NOW, 4, 7)
    assert connection.events == ["commit", "close"]
    assert messages(rowcount=0)[0].mark_read(7, 4, NOW) is False


def test_who_was_told_has_name_phone_and_whether_they_read_it():
    rows = [("Rani Devi", "91234567", None), ("Sam Lee", None, datetime(2026, 12, 15))]
    store, cursor, _ = messages([rows])
    assert store.told(1) == [
        {"senior": "Rani Devi", "phone": "91234567", "read": False},
        {"senior": "Sam Lee", "phone": None, "read": True},
    ]
    sql, params = cursor.calls[0]
    assert "LEFT JOIN senior_details" in sql and params == (1,)


def test_the_message_code_never_deletes_and_only_sets_the_read_time():
    code = Path("silvercare/messages.py").read_text(encoding="utf-8")
    assert not re.search(r"DELETE\s+FROM", code)
    for assignments in re.findall(r"UPDATE messages SET (.*?)\bWHERE\b", code, re.DOTALL):
        assert set(re.findall(r"(\w+)\s*=", assignments)) == {"read_at"}
