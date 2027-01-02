"""The one-off script that sorts existing activities into categories."""

import pytest

from categorize_activities import guess_category, main, plan


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Chair yoga", "exercise"),
        ("Tai chi in the park", "exercise"),
        ("Walking club", "exercise"),
        ("Phone skills class", "learning"),
        ("Karaoke afternoon", "arts"),
        ("Watercolour painting", "arts"),
        ("Movie matinee", "arts"),
        ("Tea and chat", "social"),
        ("Craft hour", "arts"),
        ("Something unexpected", None),
        ("Smart start", None),  # "art" inside a word does not count
        ("Teaching day", None),  # "tea" is not "teaching"
        ("Art for fun", "arts"),
        ("Singapore river tour", None),  # "sing" is not "Singapore"
        ("Singing together", "arts"),
    ],
)
def test_a_title_points_to_a_category(title, expected):
    assert guess_category(title) == expected


def test_only_activities_on_the_default_category_change():
    rows = [
        (1, "Chair yoga", "social"),  # default, matches: change
        (2, "Chair yoga", "learning"),  # an administrator chose this: leave it
        (3, "Mystery outing", "social"),  # no word matches: leave it
        (4, "Tea and chat", "social"),  # matches social, already social: nothing to do
    ]
    assert plan(rows) == [(1, "Chair yoga", "exercise")]


def test_running_the_plan_on_its_own_result_changes_nothing_more():
    rows = [(1, "Chair yoga", "social"), (2, "Karaoke afternoon", "social")]
    done = [(i, t, c) for i, t, c in plan(rows)]
    assert plan([(i, t, c) for i, t, c in done]) == []


class FakeCursor:
    def __init__(self, rows, column=True):
        self.rows, self.column, self.calls, self.result = rows, column, [], None

    def execute(self, sql, params=()):
        self.calls.append((sql, tuple(params)))
        self.result = [(8 if self.column else None,)] if "COL_LENGTH" in sql else self.rows

    def fetchone(self):
        return self.result[0]

    def fetchall(self):
        return self.result


class FakeConnection:
    def __init__(self, cursor):
        self._cursor, self.commits, self.closed = cursor, 0, False

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        pass

    def close(self):
        self.closed = True


def run(monkeypatch, cursor, argv):
    connection = FakeConnection(cursor)
    monkeypatch.setattr("categorize_activities.db.connect", lambda: connection)
    monkeypatch.setattr("categorize_activities.db.apply_schema", lambda _conn: None)
    main(argv)
    return connection


ROWS = [(1, "Chair yoga", "social"), (2, "Mystery outing", "social")]


def test_by_default_it_only_shows_what_would_change(monkeypatch, capsys):
    cursor = FakeCursor(ROWS)
    connection = run(monkeypatch, cursor, [])
    assert not any("UPDATE" in sql for sql, _ in cursor.calls)
    assert connection.commits == 0 and connection.closed
    assert "would set #1" in capsys.readouterr().out


def test_apply_updates_with_parameters_and_commits(monkeypatch):
    cursor = FakeCursor(ROWS)
    connection = run(monkeypatch, cursor, ["--apply"])
    updates = [(sql, params) for sql, params in cursor.calls if "UPDATE" in sql]
    assert updates == [("UPDATE activities SET category = ? WHERE id = ?", ("exercise", 1))]
    assert connection.commits == 1


def test_it_stops_when_the_column_is_missing(monkeypatch):
    with pytest.raises(SystemExit):
        run(monkeypatch, FakeCursor(ROWS, column=False), [])
