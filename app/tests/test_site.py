import json
import re
from pathlib import Path

import pytest

from silvercare import create_app


@pytest.fixture
def client():
    app = create_app()
    app.testing = True
    return app.test_client()


@pytest.fixture
def page(client):
    return client.get("/").get_data(as_text=True)


@pytest.fixture
def translations():
    path = Path(__file__).parents[1] / "silvercare" / "translations.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_home_page(client, page):
    assert client.get("/").status_code == 200
    assert "SilverCare" in page


def test_caregivers_tile_keeps_existing_route(page, translations):
    tile = re.search(r'<button class="tile" data-open="people"[^>]*>.*?</button>', page)
    assert tile is not None
    assert 'data-i="caregivers"' in tile.group(0)
    assert translations["en"]["caregivers"] == "My caregivers"
    assert 'id="screen-people"' in page
    assert 'data-i="caregivers"' in page


def test_caregiver_permissions_are_translated(page, translations):
    assert 'data-i="consent"' in page
    assert translations["en"]["consent"] == (
        "Lina can see and book the activities on the behalf of her parents. "
        "Appointment can be amended at any time."
    )
    assert all(words["consent"] for words in translations.values())


def test_medication_plan_tile_keeps_existing_route(page, translations):
    tile = re.search(
        r'<button[^>]*class="tile"[^>]*data-open="medication"[^>]*>.*?</button>',
        page,
    )
    assert tile is not None
    assert 'data-i="medicationTab"' in tile.group(0)
    assert translations["en"]["medicationTab"] == "Medication Plan"
    assert all(words["medicationTab"] for words in translations.values())


@pytest.mark.parametrize("name", ["logo", "garden", "pill"])
def test_art_loads(client, page, name):
    src = f"/static/art/{name}.svg"
    tags = [tag for tag in re.findall(r"<img[^>]*>", page) if src in tag]
    assert len(tags) == 1
    assert 'alt=""' in tags[0]
    response = client.get(src)
    assert response.status_code == 200
    assert response.mimetype == "image/svg+xml"


@pytest.mark.parametrize("lang", ["en", "zh", "ta"])
def test_languages_kept(page, lang):
    assert f'data-lang="{lang}"' in page


def test_no_personal_or_medicine_names(page):
    assert not re.search(r"Lily|Metformin|Amlodipine", page)


def test_unknown_address(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert 'href="/"' in response.get_data(as_text=True)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_security_headers(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert (
        response.headers["Strict-Transport-Security"]
        == "max-age=31536000; includeSubDomains"
    )


@pytest.mark.parametrize("path", ["/", "/nope"])
def test_pages_only_load_their_own_files(client, path):
    response = client.get(path)
    assert response.headers["Content-Security-Policy"] == (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    # The rule above blocks styles and scripts written into the page.
    page = response.get_data(as_text=True)
    assert not re.search(r"<style|\sstyle=|\son\w+=", page)


@pytest.mark.parametrize(
    "claim",
    [
        "A coordinator will follow up",
        "A place has been held for you",
        "Reminder set for 10 minutes",
        "Access settings opened",
        "Reminder marked as seen",
    ],
)
def test_demo_never_claims_to_have_acted(client, page, claim):
    script = client.get("/static/site.js").get_data(as_text=True)
    assert claim not in page + script


def test_every_demo_button_has_a_notice_in_every_language(page, translations):
    keys = re.findall(r'data-notice="(\w+)"', page)
    assert set(keys) == {"demoBooked", "demoReminder", "demoAccess"}
    for words in translations.values():
        assert all(
            words[key]
            for key in [*keys, "demoSeen", "demoSent", "chooseFirst"]
        )


def test_languages_have_the_same_words(translations):
    assert set(translations) == {"en", "zh", "ta"}
    assert translations["en"].keys() == translations["zh"].keys() == translations["ta"].keys()


def test_medication_actions_are_translated(page, translations):
    assert 'data-medication-action="taken"' in page
    assert 'data-medication-action="undo"' in page
    for words in translations.values():
        assert all(
            words[key] for key in ["takeMedication", "taken", "takenAt", "undo"]
        )
        assert "{time}" in words["takenAt"]


def test_medication_prompt_is_translated(page, translations):
    assert 'data-i="medicationPrompt"' in page
    assert "This screen helps you remember your schedule." not in page
    for words in translations.values():
        assert words["medicationPrompt"]


def test_home_medication_card_is_keyboard_operable_and_translated(page, translations):
    assert 'id="homeMedicationCard"' in page
    assert 'role="button"' in page
    assert 'tabindex="0"' in page
    assert 'data-open="medication"' in page
    assert 'id="homeMedicationTakenAt"' in page
    for words in translations.values():
        assert words["todayMedTime"]
        assert words["upcomingMedication"]
        assert "{time}" in words["takenAt"]


def test_every_label_can_be_translated(page, translations):
    labels = set(re.findall(r'data-(?:i|placeholder)="(\w+)"', page))
    assert labels
    assert labels <= translations["en"].keys()


def test_help_message_has_accessible_name(page):
    textarea = re.search(r"<textarea[^>]*>", page)
    assert textarea is not None
    assert 'aria-label="' in textarea.group(0)


@pytest.mark.parametrize("name", ["site.css", "site.js"])
def test_page_files_load(client, page, name):
    assert f"/static/{name}" in page
    assert client.get(f"/static/{name}").status_code == 200


def test_text_size_buttons_resize_all_text(client):
    # Most text is sized in rem, which follows the html element, not the body.
    css = client.get("/static/site.css").get_data(as_text=True)
    assert re.search(r"html\s*{\s*font-size:\s*calc\(var\(--base\) \* 16 / 22\)", css)
