"""REST API-ийн integration тестүүд (Лаб 8)."""

import pytest
from fastapi.testclient import TestClient

from api import app
from app import DISEASES


@pytest.fixture(name="client", scope="module")
def fixture_client():
    """Апп-ыг асааж (lifespan → init_db), тестийн HTTP клиент өгнө."""
    with TestClient(app) as c:  # lifespan → init_db() ажиллана
        yield c


def fake_image(seed=b"leaf"):
    """JPEG-ийн гарын үсэгтэй (FF D8 FF), 1KB-аас том хуурамч зураг үүсгэнэ."""
    return b"\xff\xd8\xff\xe0" + seed * 400  # Лаб 12: magic bytes шалгалтыг давна


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"


def test_diseases_seeded_from_app(client):
    names = {d["name"] for d in client.get("/api/diseases").json()}
    assert names == set(DISEASES.values())


def test_create_diagnosis(client):
    r = client.post(
        "/api/diagnoses",
        data={"plant_name": "Улаан лооль"},
        files={"image": ("leaf.jpg", fake_image(), "image/jpeg")},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["disease"] in DISEASES.values()
    assert body["status"] == ("AI_DONE" if body["confidence"] >= 0.70 else "NEEDS_REVIEW")


def test_blurry_image_rejected(client):
    r = client.post(
        "/api/diagnoses",
        data={"plant_name": "Өргөст хэмх"},
        files={"image": ("tiny.jpg", b"x" * 10, "image/jpeg")},
    )
    assert r.status_code == 422


def test_history_lists_diagnoses(client):
    assert len(client.get("/api/diagnoses").json()) >= 1


def test_text_file_named_jpg_rejected(client):
    r = client.post(
        "/api/diagnoses",
        data={"plant_name": "Улаан лооль"},
        files={"image": ("leaf.jpg", b"not an image " * 200, "image/jpeg")},
    )
    assert r.status_code == 422
