"""What a senior chooses to add about themselves: phone, access needs and one contact.

Everything is optional. Phone numbers are stored as eight digits. Every query sends
values as parameters, and always names the senior by the id the caller gives, which
the pages take from the signed-in session.
"""

import re
import unicodedata

from silvercare.accounts import name_problem, remove_invisible

NEEDS = ("wheelchair", "walking", "hearing", "large_print")
RELATIONSHIPS = ("son", "daughter", "spouse", "friend", "other")
PHONE_PATTERN = re.compile(r"[3689][0-9]{7}")
# The rules for a name are the account's own; only the messages are about the contact.
CONTACT_NAME_PROBLEMS = {
    "nameNeeded": "contactNameNotValid",
    "nameNotAllowed": "contactNameNotAllowed",
}


# What staff see for each stored value (English only: the admin pages are English only).
NEED_NAMES = {
    "wheelchair": "Wheelchair access",
    "walking": "Walking support",
    "hearing": "Hearing help",
    "large_print": "Large print",
}
RELATIONSHIP_NAMES = {
    "son": "Son",
    "daughter": "Daughter",
    "spouse": "Husband or wife",
    "friend": "Friend or neighbour",
    "other": "Other",
}


def read_phone(text: str) -> str | None:
    """The typed number as eight digits, "" if nothing was typed, None if it is not valid."""
    # NFKC turns the wide digits of a Chinese keyboard into ordinary ones.
    digits = re.sub(r"\s", "", remove_invisible(unicodedata.normalize("NFKC", text)))
    if not digits:
        return ""
    digits = digits.removeprefix("+65")
    return digits if PHONE_PATTERN.fullmatch(digits) else None


def show_phone(phone: str) -> str:
    return f"{phone[:4]} {phone[4:]}"


def contact_problem(name: str, relationship: str, phone: str) -> str | None:
    """What is wrong with a typed contact, as a translation key. All blank is fine."""
    number = read_phone(phone)
    given = (bool(name), bool(relationship), number != "")
    if not any(given):
        return None
    if not all(given):
        return "contactNeedsAll"
    if problem := name_problem(name):
        return CONTACT_NAME_PROBLEMS[problem]
    if relationship not in RELATIONSHIPS:
        return "relationshipNotValid"
    if number is None:
        return "phoneNotValid"
    return None


def _flags(needs):
    return tuple(1 if need in needs else 0 for need in NEEDS)


class SqlDetailsStore:
    """Reads and writes senior_details. `connect` returns a new connection."""

    def __init__(self, connect):
        self._connect = connect

    def get(self, senior_id):
        """This senior's details. Someone who has added nothing has no row."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT phone, needs_wheelchair, needs_walking, needs_hearing, needs_large_print, "
                "contact_name, contact_relationship, contact_phone "
                "FROM senior_details WHERE senior_id = ?",
                (senior_id,),
            )
            row = cursor.fetchone() or (None,) * 8
        finally:
            connection.close()
        phone, *flags, contact_name, contact_relationship, contact_phone = row
        return {
            "phone": phone,
            "needs": {need for need, on in zip(NEEDS, flags, strict=True) if on},
            "contact_name": contact_name,
            "contact_relationship": contact_relationship,
            "contact_phone": contact_phone,
        }

    def _save(self, senior_id, write):
        """Run `write(cursor)` in one transaction. False when this is not a senior.

        Locking the senior's own account row first makes a second save wait for the
        first, so pressing Save twice cannot add two rows.
        """
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id FROM users WITH (UPDLOCK) WHERE id = ? AND role = 'Senior'",
                (senior_id,),
            )
            if cursor.fetchone() is None:
                return False
            write(cursor)
            connection.commit()
            return True
        finally:
            connection.close()

    def save_details(self, senior_id, display_name, phone, needs):
        """Save the name, phone (None for none) and access needs together."""
        values = (phone, *_flags(needs))

        def write(cursor):
            cursor.execute(
                "UPDATE users SET display_name = ? WHERE id = ? AND role = 'Senior'",
                (display_name, senior_id),
            )
            cursor.execute(
                "UPDATE senior_details SET phone = ?, needs_wheelchair = ?, needs_walking = ?, "
                "needs_hearing = ?, needs_large_print = ? WHERE senior_id = ?",
                (*values, senior_id),
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "INSERT INTO senior_details (senior_id, phone, needs_wheelchair, needs_walking, "
                    "needs_hearing, needs_large_print) VALUES (?, ?, ?, ?, ?, ?)",
                    (senior_id, *values),
                )

        return self._save(senior_id, write)

    def save_contact(self, senior_id, name, relationship, phone):
        """Save the emergency contact, or remove it with three None values."""
        values = (name, relationship, phone)

        def write(cursor):
            cursor.execute(
                "UPDATE senior_details SET contact_name = ?, contact_relationship = ?, "
                "contact_phone = ? WHERE senior_id = ?",
                (*values, senior_id),
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "INSERT INTO senior_details (senior_id, contact_name, contact_relationship, "
                    "contact_phone) VALUES (?, ?, ?, ?)",
                    (senior_id, *values),
                )

        return self._save(senior_id, write)
