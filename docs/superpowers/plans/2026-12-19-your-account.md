# Your account (part 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A senior can change their name, phone, access needs, emergency contact and password on the Your account page.

**Architecture:** A new `my_account` blueprint takes over `/account` from `auth.py` and adds three short form pages. Contact details live in a new `senior_details` table behind a new store. Each account gets a `session_version`, copied into the sign-in cookie, so changing a password signs out every other device.

**Tech Stack:** Flask 3.1, Jinja (`StrictUndefined`), Azure SQL through `mssql-python`, pytest, ruff. No new packages.

**Spec:** [`docs/superpowers/specs/2026-12-19-account-admin-messages-design.md`](../specs/2026-12-19-account-admin-messages-design.md), part 1 only. Parts 2 and 3 get their own plans.

## Global Constraints

- Phone: optional, stored as eight digits starting 3, 6, 8 or 9. Spaces and `+65` are accepted and removed.
- Access needs: tick boxes only (wheelchair access, walking support, hearing help, large print). No free text.
- Emergency contact: name, phone, and one of son, daughter, husband or wife, friend or neighbour, other. All three or none.
- Password: 12 to 128 characters, not the username. Five wrong tries lock the account for 15 minutes.
- Never ask for NRIC, medical conditions, home address or date of birth.
- A senior is always found by the signed-in session, never by a number in the address or form.
- Every update of a name, password or session number has `role = 'Senior'` in its SQL.
- The activity log, the server log and the cookie never hold a typed or stored value.
- Registration and the administrator's `/account` page look and work as today.
- The site blocks inline scripts and styles. Use `.js` and `.css` files.
- Every new label has an entry in all four languages. Chinese, Malay and Tamil are first drafts for a fluent speaker to check.
- Run commands from `app/`. Commit messages carry no AI author or trailer.

## Review Focus

1. **Phone typed on a Chinese keyboard or pasted** (`９１２３４５６７`, non-breaking spaces): accepted and stored as plain digits. Test in Task 3.
2. **Save tapped twice on first use:** one row, no error page. Test in Task 3 checks the lock comes first. Real concurrency needs Azure SQL.
3. **A mistake on a form:** what was typed is still there, except passwords, which are never sent back. Tests in Tasks 4 and 5.
4. **Changing a password after a lock has run out:** a fresh set of five tries, not an instant new lock. Test in Task 5.
5. **Names in Chinese or Tamil, or containing `<`:** saved and shown exactly, and escaped. Test in Task 4.

## Files

| File | Responsibility |
|---|---|
| `silvercare/schema.sql`, `grants.sql` | New column and table, and what the website may do with them |
| `silvercare/accounts.py` | Name and password rules; users table SQL, now with `session_version` |
| `silvercare/auth.py` | Sign-in, sessions and lock helpers. `/account` moves out |
| `silvercare/details.py` (new) | Phone and contact rules; `senior_details` SQL |
| `silvercare/my_account.py` (new) | The account pages |
| `silvercare/templates/account/` (new) | `overview.html`, `details.html`, `contact.html`, `password.html` |
| `silvercare/demo_data.py`, `seed_demo.py` | Made-up details for some demo seniors |

---

### Task 1: Database changes and permissions

**Files:** Modify `silvercare/schema.sql`, `silvercare/grants.sql`, `docs/stage2-database-setup.md`. Test: `tests/test_database.py`, `tests/test_grants.py`.

**Produces:** column `users.session_version INT NOT NULL DEFAULT 1`; table `dbo.senior_details`:

| Column | Type |
|---|---|
| `senior_id` | `INT PRIMARY KEY REFERENCES dbo.users (id)` |
| `phone`, `contact_phone` | `NVARCHAR(8) NULL` |
| `needs_wheelchair`, `needs_walking`, `needs_hearing`, `needs_large_print` | `BIT NOT NULL DEFAULT 0` |
| `contact_name` | `NVARCHAR(100) NULL` |
| `contact_relationship` | `NVARCHAR(20) NULL`, constraint `ck_senior_details_relationship`: `son`, `daughter`, `spouse`, `friend`, `other` |

- [ ] **Step 1: Start the branch.** `git switch -c feat/your-account origin/main`. Commit the approved design and this plan by path: `docs: design and plan for account, admin and messages`.

- [ ] **Step 2: Write the failing tests.** In `test_database.py`, rename the schema test to `test_schema_has_the_seven_tables_and_runs_again_safely`, add `senior_details` to its tables, change the count to 12, and add:

```python
assert any("COL_LENGTH('dbo.users', 'session_version')" in s and "DEFAULT 1" in s for s in statements)
```

In `test_grants.py`, add `senior_details` to `TABLES_IN_USE`, rename the users test to `test_users_can_only_have_the_lock_and_own_account_columns_updated`, and expect exactly:

```python
{"failed_attempts", "locked_until", "display_name", "password_hash", "session_version"}
```

```python
def test_senior_details_can_be_read_added_and_changed_but_never_deleted(sql):
    for verb in ("SELECT", "INSERT"):
        assert re.search(rf"GRANT\s+{verb}\s+ON\s+dbo\.senior_details\s+TO\s+{ROLE}", sql, re.IGNORECASE)
    updates = re.findall(r"GRANT\s+UPDATE\s+ON\s+dbo\.senior_details\s*\(([^)]*)\)", sql, re.IGNORECASE)
    assert [{c.strip() for c in u.split(",")} for u in updates] == [{
        "phone", "needs_wheelchair", "needs_walking", "needs_hearing", "needs_large_print",
        "contact_name", "contact_relationship", "contact_phone",
    }]
    assert re.search(rf"DENY\s+DELETE\s+ON\s+dbo\.senior_details\s+TO\s+{ROLE}", sql, re.IGNORECASE)


def test_role_username_and_demo_flag_are_never_updatable(sql):
    columns = re.search(r"GRANT\s+UPDATE\s+ON\s+dbo\.users\s*\(([^)]*)\)", sql, re.IGNORECASE).group(1)
    assert not {"role", "username", "is_demo"} & {c.strip() for c in columns.split(",")}
```

- [ ] **Step 3:** Run `python -m pytest tests/test_database.py tests/test_grants.py -q`. Expected: the changed tests fail.

- [ ] **Step 4: Change the SQL files.** In `schema.sql`, put `session_version` in the `users` CREATE and add a separate guarded `ALTER` for existing databases, like `sort_order`. Create `senior_details` after `users`. In `grants.sql`, replace the comment that says there is no way to change a password: it now can, and `accounts.py` limits it to seniors.

- [ ] **Step 5: Update `docs/stage2-database-setup.md`.** Section 6: the website may also change a name, password and session number. Section 7: name the new table, and say that when `schema.sql` also changed, run `db.apply_schema(conn)` before `db.apply_grants(conn)`.

- [ ] **Step 6:** Run the same tests. Expected: pass. Commit: `feat: add senior details table and session number`.

---

### Task 2: Sign out other devices when the session number changes

**Files:** Modify `silvercare/accounts.py`, `silvercare/auth.py`. Test: `tests/test_auth.py`.

**Produces:**
- User dicts carry `session_version: int` (added last in `COLUMNS` and `USER_KEYS`).
- `accounts.FIRST_SESSION_VERSION = 1`, used for a newly registered account.
- `auth.start_session(user_id: int, session_version: int) -> None`, replacing `_start_session`. The cookie key is `ver`.

- [ ] **Step 1: Write the failing tests.** `FakeStore.add` sets `"session_version": 1`. Add the eighth value to the two SQL row tests.

```python
def test_a_new_session_number_signs_the_device_out(browser, store):
    browser.login()
    store.users[1]["session_version"] = 2
    assert browser.get("/account").status_code == 302


def test_a_cookie_without_a_session_number_is_signed_out(browser):
    browser.login()
    with browser.client.session_transaction(base_url="https://localhost") as session:
        del session["ver"]
    assert browser.get("/account").status_code == 302


def test_the_front_page_shows_sign_in_to_an_old_session(browser, store):
    browser.login()
    store.users[1]["session_version"] = 2
    page = browser.get("/")
    assert page.status_code == 200 and 'id="login-form"' in page.get_data(as_text=True)


def test_a_new_account_is_signed_in_with_the_first_session_number(browser):
    register_form(browser)
    assert browser.get("/account").status_code == 200
```

- [ ] **Step 2:** Run `python -m pytest tests/test_auth.py -q`. Expected: the first three fail.
- [ ] **Step 3: Implement.** In `current_user()`, after loading the user, clear the session and treat the visitor as signed out if `session.get("ver")` is not the user's `session_version`. Add this rule to the list at the top of `auth.py`.
- [ ] **Step 4:** Run the whole suite. Expected: pass. Commit: `feat: sign out sessions with an old session number`.

---

### Task 3: Rules and storage for a senior's details

**Files:** Create `silvercare/details.py`, `tests/test_details.py`. Modify `silvercare/accounts.py`, `tests/test_grants.py`.

**Produces, in `accounts.py`:**
- `MESSAGES: dict[str, str]`: the English text for `nameNeeded`, `nameNotAllowed`, `passwordLength` and `passwordSame`. The texts are the four that `check_new_account` uses today.
- `name_problem(display_name: str) -> str | None` and `password_problem(password: str, username: str) -> str | None`, each returning a key of `MESSAGES`. `check_new_account` now uses both and returns the same sentences in the same order.

**Produces, in `details.py`:**
- `NEEDS = ("wheelchair", "walking", "hearing", "large_print")`
- `RELATIONSHIPS = ("son", "daughter", "spouse", "friend", "other")`
- `read_phone(text: str) -> str | None`: `""` for blank, eight digits if valid, `None` if not.
- `show_phone(phone: str) -> str`: `"30000001"` becomes `"3000 0001"`.
- `contact_problem(name: str, relationship: str, phone: str) -> str | None`: takes the typed phone. Returns `contactNeedsAll`, `contactNameNotValid`, `relationshipNotValid`, `phoneNotValid` or `None`.
- `SqlDetailsStore(connect)` with:
  - `get(senior_id) -> dict`: keys `phone`, `needs` (a set of `NEEDS`), `contact_name`, `contact_relationship`, `contact_phone`. With no row: `None` values and an empty set.
  - `save_details(senior_id, display_name, phone: str | None, needs: set[str]) -> bool`
  - `save_contact(senior_id, name: str | None, relationship: str | None, phone: str | None) -> bool`

- [ ] **Step 1: Write the failing tests.**

```python
@pytest.mark.parametrize("typed, stored", [
    ("", ""), ("   ", ""), ("30000001", "30000001"), ("3000 0001", "30000001"),
    ("+65 3000 0001", "30000001"), ("+6580000001", "80000001"),
    ("65000001", "65000001"),                      # starts with 65, but is a full number
    ("３０００\u00a0０００１", "30000001"),          # Chinese keyboard, non-breaking space
    ("6530000001", None), ("20000001", None), ("3000001", None), ("300000011", None),
    ("3000-0001", None), ("call me", None),
])
def test_read_phone(typed, stored):
    assert read_phone(typed) == stored


@pytest.mark.parametrize("name, relationship, phone, problem", [
    ("", "", "", None),
    ("Anna Tan", "daughter", "3000 0001", None),
    ("Anna Tan", "", "", "contactNeedsAll"),
    ("", "daughter", "", "contactNeedsAll"),
    ("", "", "30000001", "contactNeedsAll"),
    ("A" * 101, "son", "30000001", "contactNameNotValid"),
    ("Anna\x00", "son", "30000001", "contactNameNotValid"),
    ("Anna Tan", "doctor", "30000001", "relationshipNotValid"),
    ("Anna Tan", "son", "123", "phoneNotValid"),
])
def test_contact_problem(name, relationship, phone, problem):
    assert contact_problem(name, relationship, phone) == problem
```

Store tests, using a fake connection that records `(sql, params)`, as in `test_auth.py`:

| Test | Asserts |
|---|---|
| `test_saving_locks_the_seniors_own_account_row_first` | For both saves, the first statement is `SELECT id FROM users WITH (UPDLOCK) WHERE id = ? AND role = 'Senior'` with the id as its parameter |
| `test_saving_for_someone_who_is_not_a_senior_changes_nothing` | With no row from that SELECT: returns `False`, no more statements, no commit |
| `test_a_first_save_adds_a_row_and_a_later_save_changes_it` | `rowcount` 0 leads to an INSERT; `rowcount` 1 does not |
| `test_details_and_name_are_saved_in_one_commit` | `save_details` updates `users` and `senior_details` with one commit |
| `test_typed_values_are_parameters_never_sql_text` | A name of `x' OR '1'='1` appears only in the parameters |
| `test_a_senior_with_no_row_gets_empty_details` | `get` returns the empty shape above |

In `test_grants.py`:

```python
def test_the_details_code_stays_inside_what_is_granted():
    code = (PACKAGE / "details.py").read_text(encoding="utf-8")
    assert set(re.findall(r"(?:FROM|INTO|UPDATE)\s+(\w+)", code)) == {"users", "senior_details"}
    assert not re.search(r"DELETE\s+FROM", code)


def test_name_password_and_session_number_change_only_for_a_senior():
    for path in PACKAGE.glob("*.py"):
        for statement in re.findall(r"UPDATE users SET .*?\bWHERE\b[^)]*", path.read_text(encoding="utf-8"), re.DOTALL):
            if re.search(r"(display_name|password_hash|session_version)\s*=", statement):
                assert "role = 'Senior'" in statement, (path.name, statement)
```

- [ ] **Step 2:** Run `python -m pytest tests/test_details.py tests/test_grants.py -q`. Expected: fails, no module `silvercare.details`.
- [ ] **Step 3: Implement.** In `read_phone`: NFKC-normalise, remove all whitespace, remove one leading `+65`, then match `[3689][0-9]{7}`. In each save: lock, UPDATE, INSERT if `rowcount` is 0, commit. Locking first is what makes a double tap safe. Close the connection in `finally`, like the other stores. Each store method writes `UPDATE senior_details SET` on one line so the grants test can read it.
- [ ] **Step 4:** Run the whole suite. Expected: pass, including the unchanged registration tests. Commit: `feat: rules and storage for a senior's contact details`.

---

### Task 4: Account page, details form and contact form

**Files:** Create `silvercare/my_account.py`, `templates/account/overview.html`, `details.html`, `contact.html`, `tests/test_my_account.py`. Modify `silvercare/__init__.py`, `auth.py` (remove `/account`), `templates/site_page.html`, `translations.json`, `static/page.js`, `static/page.css`, `tests/test_auth.py`. Also pass `details_store=FakeDetails(store)` where a senior opens `/account` in `test_activities.py`, `test_admin_care.py`, `test_front_page.py` and `test_reminders.py`.

**Consumes:** everything Task 3 produces.

**Produces:**
- `create_app(..., details_store=None)`, stored as `app.config["DETAILS_STORE"]`.
- Blueprint `my_account.bp`; `GET /account`; `GET` and `POST` for `/account/details` and `/account/contact`.
- `_senior()`, as in `care.py`: an administrator gets 404 on the form pages.
- `flash(key, "key")`: `site_page.html` shows a message in this category through `data-i`, so it is translated. Other messages are unchanged.
- `[data-open-language]`: any button with this attribute opens the language panel.
- `FakeDetails(store)` in `tests/test_auth.py`: the same three methods in memory. `save_details` also changes the name in `store`.

**Form fields:** details: `display_name`, `phone`, `needs` (repeated). Contact: `contact_name`, `contact_relationship`, `contact_phone`.

**Labels (English).** Reuse `yourAccount`, `signOut`, `signedInAs`, `password` and `daughter`.

| Key | Text |
|---|---|
| `changeButton` / `saveButton` / `backToAccount` | Change / Save / ‹ Back to your account |
| `yourDetails` / `yourName` / `phoneNumber` | Your details / Your name / Phone number |
| `phoneHint` | 8 digits. You can leave this empty. |
| `whatHelpsYou` | What helps you |
| `needWheelchair` / `needWalking` / `needHearing` / `needLargePrint` | Wheelchair access / Walking support / Hearing help / Large print |
| `emergencyContact` / `contactName` / `contactPhone` | Emergency contact / Contact's name / Contact's phone number |
| `contactRelationship` / `chooseOne` | Who they are to you / Choose one |
| `relSon` / `relSpouse` / `relFriend` / `relOther` | Son / Husband or wife / Friend or neighbour / Other |
| `askContactFirst` | Please check with this person first. |
| `contactHint` | Fill in all three, or leave all three empty. |
| `notGiven` | Not given |
| `privacyNote` | Only you and care centre staff can see these details. |
| `demoDetailsNote` | This is a demo. Please use made-up details. |
| `languageAndText` / `thisDeviceOnly` | Language and text size / This is remembered on this device only. |
| `detailsSaved` / `contactSaved` | Your details are saved. / Your emergency contact is saved. |
| `nameNeeded`, `nameNotAllowed`, `passwordLength`, `passwordSame` | As in `accounts.MESSAGES` |
| `phoneNotValid` | Enter an 8-digit Singapore phone number that starts with 3, 6, 8 or 9. |
| `contactNeedsAll` | Fill in the name, phone number and who they are to you, or leave all three empty. |
| `contactNameNotValid` | Enter your contact's name, up to 100 characters. |
| `relationshipNotValid` | Choose who this person is to you. |

- [ ] **Step 1: Write the failing tests** in `test_my_account.py` (fixtures as in `test_care.py`; `save(browser, path, **fields)` adds the token and posts).

| Test | Asserts |
|---|---|
| `test_a_senior_sees_four_cards_and_sign_out` | `yourDetails`, `emergencyContact`, `password`, `languageAndText`, `signOut`, `privacyNote` and `data-open-language` are on the page |
| `test_empty_details_say_not_given` | `notGiven` appears |
| `test_details_are_saved_and_shown` | 302 to `/account`; then shows the new name, `3000 0001`, `needWheelchair` and `detailsSaved` |
| `test_clearing_a_field_removes_it` | Saved phone and needs, then posted blank: stored `None` and `set()` |
| `test_a_contact_is_saved_shown_and_cleared` | All three saved; then all blank stores three `None` |
| `test_a_mistake_keeps_what_was_typed` | Bad phone: 400, `phoneNotValid`, the typed name and phone still in the form, nothing stored |
| `test_a_made_up_need_is_refused` | `needs=["wheelchair", "diabetes"]` gives 400, nothing stored |
| `test_names_in_any_language_are_shown_and_escaped` | `陈美玲`, `ராணி` and `<b>Rani</b>` each come back exactly, the last as `&lt;b&gt;` |
| `test_a_form_cannot_name_another_senior` | As rani, posting `senior_id` and `id` of another senior: only rani's details change |
| `test_signed_out_visitors_go_to_sign_in` | All three pages redirect to `/login` |
| `test_an_administrator_sees_the_page_they_had_and_no_forms` | `/account` is 200 without `emergencyContact`; both form pages are 404 for GET and POST |
| `test_posts_need_the_form_token` | No token gives 400, nothing stored |
| `test_changes_are_logged_without_the_values` | Events are `("details_changed", "users/1")` and `("contact_changed", "users/1")`; no name or phone in `repr(store.events)` |
| `test_pages_are_not_cached` | `no-store` on all three |
| `test_the_page_is_unavailable_without_a_key` | `/account` is 503 with `environ={}` |
| `test_every_label_is_in_all_four_languages` | Every `data-i` key on these pages, and every key in `accounts.MESSAGES`, is in each language; the English text equals `MESSAGES` |

- [ ] **Step 2:** Run `python -m pytest tests/test_my_account.py -q`. Expected: fails.
- [ ] **Step 3: Implement.** The blueprint's `before_request` repeats `auth.guard`'s two checks (503 without a key, token on POST) and `after_request` sets `no-store`. An administrator still gets the current `auth/account.html`. Each problem shows as `<p data-i="key">` in the existing alert box. The relationship field is a `<select>` whose first option is blank, so it can be cleared. Phone fields use `type="tel"`; contact fields use `autocomplete="off"`. The Password card has no Change link until Task 5 adds its form. Build on `.care-form`, `.care-choice`, `.today-event` and `.page-button`; add CSS only for text inputs and the select, using the theme colours.
- [ ] **Step 4:** Run the whole suite and `python -m ruff check .`. Expected: pass. Commit: `feat: seniors can change their details and emergency contact`.

---

### Task 5: Change a password

**Files:** Create `templates/account/password.html`. Modify `silvercare/accounts.py`, `auth.py`, `my_account.py`, `translations.json`, `templates/account/overview.html`, `tests/conftest.py`, `tests/test_auth.py`, `tests/test_my_account.py`.

**Consumes:** `auth.start_session` (Task 2), `password_problem` (Task 3), `_senior()` and `flash(key, "key")` (Task 4).

**Produces:**
- `SqlUserStore.change_password(user_id: int, password_hash: str) -> int | None`: the new session number, or `None` if this is not a senior. One statement sets the hash, adds one to `session_version`, sets `failed_attempts = 0` and `locked_until = NULL`, and requires `role = 'Senior'`. `FakeStore` gets the same method.
- In `auth.py`, taken out of `login()` and used by both:
  - `is_locked(user: dict) -> bool`: if the lock has run out, clears the failures and returns `False`.
  - `password_matches(password_hash: str, typed: str) -> bool`: `False` over 128 characters, without hashing.
  - `record_wrong_password(user: dict, action: str) -> None`: logs, counts, and locks at five.
- `GET` and `POST /account/password`; fields `current_password`, `new_password`, `new_password_again`.

**Labels (English):**

| Key | Text |
|---|---|
| `changePassword` | Change your password |
| `currentPassword` / `newPassword` / `newPasswordAgain` | Current password / New password / New password again |
| `passwordHint` | At least 12 characters. Three or four words together are easier to remember. |
| `otherDevicesNote` | Your other devices will be signed out. |
| `passwordChanged` | Your password is changed. Your other devices are signed out. |
| `passwordsDiffer` | The two new passwords are not the same. |
| `wrongCurrentPassword` | Your current password is not right. |
| `tooManyTries` | Too many wrong tries. Please wait 15 minutes. |

- [ ] **Step 1: Write the failing tests.**

| Test | Asserts |
|---|---|
| `test_changing_the_password_keeps_this_device_and_signs_out_others` | Two browsers signed in as rani; one changes it: 302, then 200 with `passwordChanged`; the other gets 302. The old password no longer signs in and the new one does |
| `test_a_wrong_current_password_changes_nothing_and_counts` | 400, `wrongCurrentPassword`, `failed_attempts == 1`, hash unchanged |
| `test_wrong_tries_here_and_at_sign_in_share_one_lock` | Three wrong tries here and two at sign-in lock the account |
| `test_a_locked_account_is_refused_even_with_the_right_password` | 429, `tooManyTries`, hash unchanged |
| `test_a_lock_that_has_run_out_gives_five_fresh_tries` | Lock, move the clock 15 minutes, one wrong try: not locked, `failed_attempts == 1` |
| `test_new_password_rules` (parametrized) | 11 characters and 129 characters give `passwordLength`; the username in another letter case gives `passwordSame` (use a 12-character username); different second entry gives `passwordsDiffer`. Each is 400, and `failed_attempts` stays 0 |
| `test_typed_passwords_are_never_sent_back` | After each kind of mistake, no typed password is in the HTML |
| `test_password_events_hold_no_password` | Events are `password_change_failed`, then `password_changed`; on the fifth wrong try also `account_locked`; no password in `repr(store.events)` |
| `test_an_administrator_cannot_change_a_password_here` | GET and POST give 404 |
| `test_the_changed_password_is_stored_as_scrypt` | Marked `real_password_hashes`; the hash starts with `scrypt:` |
| `test_sql_change_password_is_one_statement_for_a_senior_only` (in `test_auth.py`) | One statement with `role = 'Senior'` and `session_version = session_version + 1`; parameters are `("new-hash", 7)`; one commit; returns `None` for no row |

- [ ] **Step 2:** Run `python -m pytest tests/test_my_account.py tests/test_auth.py -q`. Expected: the new tests fail.
- [ ] **Step 3: Implement.** Order of checks: locked, then the new password's rules, then the current password. A typing mistake in the new password therefore never uses up a try. On success, call `start_session` with the new number first and `flash` second, because starting a session clears it. Add `silvercare.my_account` to `HASHING_MODULES` in `conftest.py`. Use `autocomplete="current-password"` and `"new-password"`.
- [ ] **Step 4:** Run the whole suite and ruff. Expected: pass, with every existing sign-in test unchanged. Commit: `feat: seniors can change their password`.

---

### Task 6: Demo data

**Files:** Modify `silvercare/demo_data.py`, `seed_demo.py`. Test: `tests/test_database.py`.

**Produces:** `build_demo_data(...)["senior_details"]`: a list of dicts with `username` and the keys that `SqlDetailsStore.get` returns.

Details for four seniors; the other four stay empty. Phone numbers are `3000 0001` to `3000 0008`, chosen to look made up.

| Senior | Phone | Needs | Contact |
|---|---|---|---|
| `mei.lim` | 30000001 | walking, large print | Daniel Lim, son, 30000002 |
| `raj.kumar` | 30000003 | hearing | Priya Kumar, daughter, 30000004 |
| `grace.ong` | 30000005 | wheelchair | Peter Ong, spouse, 30000006 |
| `ahmad.hassan` | 30000007 | none | Siti Hassan, friend, 30000008 |

- [ ] **Step 1: Write the failing tests.** Add `session_version INT DEFAULT 1` and `senior_details` to `SQLITE_SCHEMA` and `TABLES`. Extend the fill, repeat and reset tests (4 rows; still 4 after a second run; 0 after reset). Add:
  - `test_demo_details_follow_the_sites_own_rules`: every phone passes `read_phone`, and every contact passes `contact_problem`.
  - `test_seeding_again_restores_the_demo_details`: change mei.lim's phone and add a row for sofia.tan; after seeding, the phone is back and sofia.tan has no row.
  - `test_seeding_again_signs_out_old_sessions`: `session_version` goes up when the seed resets a password.
- [ ] **Step 2:** Run `python -m pytest tests/test_database.py -q`. Expected: the new tests fail.
- [ ] **Step 3: Implement.** The seed deletes the demo seniors' details, then inserts the list. `reset_demo_rows` deletes `senior_details` before `users`. Do not use `rng` for the details, so the other demo data stays the same. Update the top comment in `demo_data.py`, which says no phone details appear: they do now, and are made up.
- [ ] **Step 4:** Run the whole suite. Expected: pass. Commit: `feat: made-up contact details for some demo seniors`.

---

### Task 7: Check, record and open the pull request

- [ ] **Step 1: Look at it in a browser.** Run the site with the in-memory test stores from a throwaway script outside the repository. Check the account page and three forms at phone width (375) and desktop width, at the largest text size, in dark mode and high contrast, and in all four languages. Check the keyboard reaches everything and the Language card's button opens the panel. Fix what is wrong.
- [ ] **Step 2: Security check.** Run the `senior-security-engineer` skill on the branch diff, as `security-rules.md` asks. Fix real findings, each with a test.
- [ ] **Step 3: Record it.** Add to `docs/changelog/changelog.md` under the build date. Added: account page, details, contact, password change. Changed: everyone signs in again once. State the database step in the entry.
- [ ] **Step 4:** Run `python -m pytest -q` and `python -m ruff check .`. Expected: all pass. Commit.
- [ ] **Step 5: Open the pull request** after the owner agrees. Put this at the top of its description: **apply `schema.sql`, then `grants.sql`, before merging. Without it nobody can sign in.** Also list the new Chinese, Malay and Tamil wording as needing a fluent speaker. Link the pull request and branch to the board card.

## Going live (the owner, one step at a time)

1. Open the temporary firewall rule (`docs/stage2-database-setup.md`, section 3, step 1).
2. Apply `schema.sql`, then `grants.sql`, from the `feat/your-account` branch (section 7).
3. Check that the current site still signs in.
4. Remove the firewall rule.
5. Approve and merge the pull request. The pipeline deploys it.
6. On the live site, with a newly registered test account: add a phone number, sign in on a second device, change the password on the first, and confirm the second is signed out.
7. Move the board card to Done.

To undo, revert the merge. The old site works with the new column and table, so the database needs no change.

The new demo details appear only after `seed_demo.py` is run again. That also resets the demo passwords, so it is optional and can wait.
