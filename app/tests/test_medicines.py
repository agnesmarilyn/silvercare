"""My medicines: a senior adds and removes their own."""

import pytest
from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore

from silvercare import create_app


class FakeMedicines:
    def __init__(self):
        self.rows = []

    def mine(self, senior_id):
        return [dict(r) for r in self.rows if r["senior_id"] == senior_id]

    def add(self, senior_id, name, instructions):
        self.rows.append(
            {"id": len(self.rows) + 1, "senior_id": senior_id, "name": name, "instructions": instructions}
        )

    def remove(self, senior_id, medicine_id):
        before = len(self.rows)
        self.rows = [r for r in self.rows if (r["senior_id"], r["id"]) != (senior_id, medicine_id)]
        return len(self.rows) < before


class NoRows:
    def mine(self, *args):
        return []


@pytest.fixture()
def setup():
    store, medicines = FakeStore(), FakeMedicines()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    app = create_app(
        store=store,
        details_store=FakeDetails(store),
        reminder_store=NoRows(),
        booking_store=NoRows(),
        medicine_store=medicines,
        clock=Clock(),
        environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    browser = Browser(app)
    browser.post("/login", {"username": "rani", "password": GOOD_PASSWORD, "csrf_token": browser.token()})
    return browser, medicines, store.get_by_username("rani")["id"]


def test_a_medicine_keyed_in_shows_on_the_home_card(setup):
    browser, _medicines, _senior_id = setup
    assert "medNone" in browser.get("/").get_data(as_text=True)
    token = browser.token("/reminders")
    browser.client.post(
        "/reminders/medicines",
        data={"csrf_token": token, "name": "Vitamin C 500mg", "instructions": "night"},
        base_url="https://localhost",
    )
    home = browser.get("/").get_data(as_text=True)
    assert "Vitamin C 500mg" in home and 'data-slot="night"' in home and "med-taken" in home


def test_someone_elses_medicine_cannot_be_removed(setup):
    browser, medicines, senior_id = setup
    medicines.add(senior_id + 1, "Other", "")
    token = browser.token("/reminders")
    response = browser.client.post(
        "/reminders/medicines/1/remove", data={"csrf_token": token}, base_url="https://localhost"
    )
    assert response.status_code == 404 and len(medicines.rows) == 1
