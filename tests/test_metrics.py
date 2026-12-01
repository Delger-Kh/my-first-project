"""Лаб 13: /metrics endpoint Prometheus форматаар metric буцааж байгааг шалгана."""

import pytest
from fastapi.testclient import TestClient

from api import app


@pytest.fixture(name="client", scope="module")
def fixture_client():
    """Апп-ыг асааж тестийн HTTP клиент өгнө."""
    with TestClient(app) as c:
        yield c


def test_metrics_endpoint_is_prometheus_text(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert "# TYPE http_requests_total counter" in r.text


def test_request_is_counted_with_route_template(client):
    client.get("/health")
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/health",status="200"}' in body
    assert "http_request_duration_seconds_bucket" in body


def test_unknown_path_is_grouped(client):
    client.get("/no/such/page/123")
    body = client.get("/metrics").text
    # Мэдэгдэхгүй URL бүр тусдаа label үүсгэхгүй, "unmatched" гэж нэгтгэгдэнэ
    assert 'path="unmatched",status="404"' in body
    assert "/no/such/page/123" not in body


def test_rejected_diagnosis_is_counted(client):
    client.post(
        "/api/diagnoses",
        data={"plant_name": "Лууван"},
        files={"image": ("tiny.jpg", b"x" * 10, "image/jpeg")},
    )
    assert 'diagnoses_total{status="REJECTED"}' in client.get("/metrics").text


def test_metrics_endpoint_not_self_counted(client):
    client.get("/metrics")
    assert 'path="/metrics"' not in client.get("/metrics").text
