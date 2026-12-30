"""My caregivers: a senior adds, edits and removes their own."""

from io import BytesIO

from test_auth import GOOD_PASSWORD, KEY, Browser, Clock, FakeDetails, FakeStore

from silvercare import create_app


class FakeCaregivers:
    def __init__(self):
        self.rows = {}

    def mine(self, senior_id):
        return [
            {"id": i, "name": r[1], "relationship": r[2], "phone": r[3], "has_photo": r[4] is not None}
            for i, r in self.rows.items() if r[0] == senior_id
        ]

    def add(self, senior_id, name, relationship, phone, photo, photo_type):
        self.rows[len(self.rows) + 1] = [senior_id, name, relationship, phone, photo, photo_type]

    def update(self, senior_id, caregiver_id, name, relationship, phone, photo, photo_type):
        row = self.rows.get(caregiver_id)
        if not row or row[0] != senior_id:
            return False
        row[1:4] = [name, relationship, phone]
        if photo is not None:
            row[4:] = [photo, photo_type]
        return True

    def remove(self, senior_id, caregiver_id):
        row = self.rows.get(caregiver_id)
        if not row or row[0] != senior_id:
            return False
        del self.rows[caregiver_id]
        return True

    def photo(self, senior_id, caregiver_id):
        row = self.rows.get(caregiver_id)
        if not row or row[0] != senior_id or row[4] is None:
            return None
        return row[5], row[4]


def test_add_edit_photo_and_remove():
    store, caregivers = FakeStore(), FakeCaregivers()
    store.add("rani", GOOD_PASSWORD, display_name="Rani Devi")
    app = create_app(
        store=store, details_store=FakeDetails(store), caregiver_store=caregivers,
        clock=Clock(), environ={"SILVERCARE_SECRET_KEY": KEY},
    )
    app.testing = True
    browser = Browser(app)
    browser.post("/login", {"username": "rani", "password": GOOD_PASSWORD, "csrf_token": browser.token()})
    token = browser.token("/caregivers")
    png = bytes.fromhex("89504e470d0a1a0a") + b"test"

    def post(path, **data):
        data["csrf_token"] = token
        return browser.client.post(path, data=data, base_url="https://localhost")

    post("/caregivers", name="Test Helper", relationship="friend", phone="", photo=(BytesIO(png), "a.png"))
    page = browser.get("/caregivers").get_data(as_text=True)
    assert "Test Helper" in page and "/caregivers/1/photo" in page
    assert browser.get("/caregivers/1/photo").data == png
    post("/caregivers/1/edit", name="New Name", relationship="son", phone="91234567")
    assert "New Name" in browser.get("/caregivers").get_data(as_text=True)
    assert caregivers.rows[1][4] == png
    bad = post("/caregivers", name="X", relationship="son", photo=(BytesIO(b"nope"), "a.png"))
    assert "error=photo" in bad.headers["Location"] and len(caregivers.rows) == 1
    post("/caregivers/1/remove")
    assert caregivers.rows == {}
