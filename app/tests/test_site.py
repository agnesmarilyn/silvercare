import re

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


def test_home_page(client, page):
    assert client.get("/").status_code == 200
    assert "SilverCare" in page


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


def test_security_header(client):
    assert client.get("/").headers["X-Content-Type-Options"] == "nosniff"
