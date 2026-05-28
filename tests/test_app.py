import sqlite3

import pytest

from app import create_app
from shortener import generate_short_code, to_base62


@pytest.fixture()
def client(tmp_path):
    app = create_app(str(tmp_path / "urls.db"))
    app.config.update(TESTING=True)

    with app.test_client() as test_client:
        yield test_client


def test_shorten_creates_and_reuses_url(client):
    response = client.post("/shorten", json={"long_url": "https://example.com/docs"})
    assert response.status_code == 201
    first = response.get_json()
    assert first["short_code"]
    assert first["reused"] is False

    response = client.post("/shorten", json={"long_url": "https://example.com/docs"})
    assert response.status_code == 200
    second = response.get_json()
    assert second["short_code"] == first["short_code"]
    assert second["reused"] is True


def test_rejects_invalid_urls(client):
    response = client.post("/shorten", json={"long_url": "example.com/no-scheme"})
    assert response.status_code == 400

    response = client.post("/shorten", json={})
    assert response.status_code == 400


def test_redirect_increments_click_count(client):
    short_code = client.post(
        "/shorten",
        json={"long_url": "https://example.com/product"}
    ).get_json()["short_code"]

    response = client.get(f"/{short_code}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/product"

    stats = client.get(f"/stats/{short_code}").get_json()
    assert stats["click_count"] == 1


def test_collision_retry_allocates_new_code(tmp_path, monkeypatch):
    db_path = tmp_path / "urls.db"
    app = create_app(str(db_path))
    app.config.update(TESTING=True)

    colliding_code = generate_short_code("https://existing.example")
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO urls (short_code, long_url, created_at) VALUES (?, ?, ?)",
            (colliding_code, "https://existing.example", 1.0),
        )

    calls = []

    def fake_generate_short_code(long_url, salt=0):
        calls.append(salt)
        return colliding_code if salt == 0 else "UNIQUE1"

    monkeypatch.setattr("app.generate_short_code", fake_generate_short_code)

    with app.test_client() as test_client:
        response = test_client.post(
            "/shorten",
            json={"long_url": "https://new.example"}
        )

    assert response.status_code == 201
    assert response.get_json()["short_code"] == "UNIQUE1"
    assert calls == [0, 1]


def test_base62_rejects_negative_numbers():
    with pytest.raises(ValueError):
        to_base62(-1)
