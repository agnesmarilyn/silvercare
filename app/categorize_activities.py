"""Sort the existing activities into categories, once, after the category column is added.

Run by the owner, signed in with `az login` as the database's Entra admin:

    set SILVERCARE_SQL_SERVER=<name>.database.windows.net
    set SILVERCARE_SQL_DATABASE=<database>
    set SILVERCARE_SQL_AUTH=ActiveDirectoryDefault
    python categorize_activities.py            (shows what would change, writes nothing)
    python categorize_activities.py --apply    (makes the changes)

It guesses from words in the title (for example "yoga" is Exercise). It only touches
activities still on the default category (`social`), so a category an administrator has
chosen is never overwritten, and it leaves an activity alone when no word matches.
Running it again changes nothing more. `--apply` also adds the `category` column first
if the database does not have it yet (the same safe step the app's schema file runs).
"""

import argparse
import re
import sys

from silvercare import db
from silvercare.activities import CATEGORY_KEYS, DEFAULT_CATEGORY

# Words in a title that point to a category. A word matches at the start of a word in the
# title ("walk" finds "Walking"; "art" does not find "Smart"). The first category that matches wins.
WORDS = {
    "exercise": ("yoga", "tai chi", "walk", "exercise", "fitness", "stretch", "dance", "swim", "zumba"),
    "learning": ("class", "workshop", "talk", "lesson", "course", "learn", "computer", "phone", "scam"),
    "arts": ("karaoke", "craft", "paint", "art\\b", "music", "sing\\b", "singing", "choir", "movie", "film", "drawing"),
    "social": ("tea\\b", "chat", "cook", "lunch", "makan", "kopi", "mahjong", "board game", "garden"),
}


def guess_category(title: str):
    """The category the title points to, or None when no word matches."""
    lowered = title.lower()
    for key, words in WORDS.items():
        if any(re.search(rf"\b{word}", lowered) for word in words):
            return key
    return None


def plan(rows):
    """From (id, title, category) rows, the (id, title, new category) changes to make."""
    changes = []
    for activity_id, title, category in rows:
        guessed = guess_category(title)
        if category == DEFAULT_CATEGORY and guessed not in (None, DEFAULT_CATEGORY):
            changes.append((activity_id, title, guessed))
    return changes


def has_category_column(cursor) -> bool:
    cursor.execute("SELECT COL_LENGTH('dbo.activities', 'category')")
    return cursor.fetchone()[0] is not None


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Sort existing activities into categories.")
    parser.add_argument("--apply", action="store_true", help="write the changes (default: only show them)")
    args = parser.parse_args(argv)

    conn = db.connect()
    try:
        if args.apply:
            db.apply_schema(conn)
        cursor = conn.cursor()
        if not has_category_column(cursor):
            sys.exit("The activities table has no category column yet. Deploy the new version or run with --apply.")
        cursor.execute("SELECT id, title, category FROM activities ORDER BY id")
        rows = [tuple(row) for row in cursor.fetchall()]
        changes = plan(rows)
        for activity_id, title, category in changes:
            print(f"{'set' if args.apply else 'would set'} #{activity_id} {title!r} -> {category}")
        if args.apply:
            for activity_id, _title, category in changes:
                assert category in CATEGORY_KEYS
                cursor.execute("UPDATE activities SET category = ? WHERE id = ?", (category, activity_id))
            conn.commit()
        print(
            f"{len(changes)} of {len(rows)} activities {'changed' if args.apply else 'would change'}; "
            f"{len(rows) - len(changes)} left as they are."
        )
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
