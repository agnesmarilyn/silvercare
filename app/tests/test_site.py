import json
import re
from pathlib import Path

import pytest

from silvercare import create_app
from silvercare.demo_data import ACTIVITIES


@pytest.fixture
def client():
    app = create_app()
    app.testing = True
    return app.test_client()


@pytest.fixture
def translations():
    path = Path(__file__).parents[1] / "silvercare" / "translations.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", ["/", "/nope", "/login"])
def test_pages_use_silvercare_favicon(client, path):
    page = client.get(path).get_data(as_text=True)
    assert (
        '<link rel="icon" type="image/svg+xml" '
        'href="/static/art/logo.svg">'
    ) in page


def test_help_copy_says_speaking_is_not_required(translations):
    assert translations["en"]["noSpeech"] == "Select an option or type"
    assert all(words["noSpeech"] for words in translations.values())



def test_home_banner_is_full_width_and_raised_without_distortion(client):
    css = client.get("/static/site.css").get_data(as_text=True)
    banner_style = re.search(r"\.art-garden\s*\{([^}]*)\}", css)
    assert banner_style is not None
    assert re.search(r"\bheight:\s*auto\s*;", banner_style.group(1))
    assert re.search(r"\bwidth:\s*calc\(100% \+ 56px\)\s*;", banner_style.group(1))
    assert re.search(r"\bmargin:\s*-36px -28px 34px\s*;", banner_style.group(1))
    assert not re.search(r"\bobject-fit:\s*cover\s*;", banner_style.group(1))
    mobile_style = re.search(
        r"@media \(max-width: 600px\)\s*\{[\s\S]*?\.art-garden\s*\{([^}]*)\}",
        css,
    )
    assert mobile_style is not None
    assert re.search(
        r"\bwidth:\s*calc\(100% \+ 36px\)\s*;", mobile_style.group(1)
    )
    assert re.search(r"\bmargin:\s*-30px -18px 28px\s*;", mobile_style.group(1))


def test_home_medication_time_has_no_parentheses(translations):
    assert translations["en"]["todayMedTime"] == "Today · 2:00 pm · Afternoon"
    assert all(
        not any(char in words["todayMedTime"] for char in "()（）")
        for words in translations.values()
    )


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
        "default-src 'self'; connect-src 'self' https://api.open-meteo.com https://api.bigdatacloud.net; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    # The rule above blocks styles and scripts written into the page.
    page = response.get_data(as_text=True)
    assert not re.search(r"<style|\sstyle=|\son\w+=", page)


def test_languages_have_the_same_words(translations):
    assert set(translations) == {"en", "zh", "ms", "ta"}
    assert (
        translations["en"].keys()
        == translations["zh"].keys()
        == translations["ms"].keys()
        == translations["ta"].keys()
    )


def test_every_demo_activity_and_place_translates(translations):
    for title, place, *_ in ACTIVITIES:
        for lang in ("en", "zh", "ms", "ta"):
            assert f"act:{title}" in translations[lang], f"{lang}: missing act:{title}"
            assert f"plc:{place}" in translations[lang], f"{lang}: missing plc:{place}"


def test_text_size_buttons_resize_all_text(client):
    # Most text is sized in rem, which follows the html element, not the body.
    css = client.get("/static/site.css").get_data(as_text=True)
    assert re.search(r"html\s*{\s*font-size:\s*calc\(var\(--base\) \* 16 / 22\)", css)


def test_not_found_page_matches_site_language(client):
    page = client.get("/nope").get_data(as_text=True)
    for lang in ["en", "zh", "ta"]:
        assert f'data-lang="{lang}"' in page
    assert 'data-i="notFoundTitle"' in page
    assert "/static/art/logo.svg" in page
    assert "/static/not_found.js" in page


@pytest.mark.parametrize("lang", ["en", "zh", "ta"])
def test_not_found_words_exist(translations, lang):
    for key in ["notFoundTitle", "notFoundBody", "notFoundHome"]:
        assert translations[lang][key]


def test_not_found_script_loads(client):
    assert client.get("/static/not_found.js").status_code == 200


@pytest.mark.parametrize("sheet", ["page.css", "not_found.css"])
def test_buttons_follow_the_theme_instead_of_a_fixed_white(sheet):
    # A fixed white background stays white in dark mode (the Sign out button did).
    css = (Path(__file__).parents[1] / "silvercare" / "static" / sheet).read_text(encoding="utf-8")
    assert not re.search(r"background(-color)?:\s*(white|#fff|#ffffff)\s*;", css, re.IGNORECASE)
