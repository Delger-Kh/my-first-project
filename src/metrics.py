"""Prometheus metrics (Лаб 13: Prometheus + Grafana хяналтын самбар).

Аппликейшн `/metrics` endpoint-оор доорх metric-үүдийг экспортлоно.
Prometheus 5 секунд тутам энэ endpoint-ийг "scrape" хийж хадгална,
Grafana Prometheus-ээс уншиж график зурна.

  http_requests_total             — нийт хүсэлтийн тоо (method, path, status)
  http_request_duration_seconds   — хариу өгөх хугацаа (histogram → p50/p95)
  http_requests_in_progress       — яг одоо боловсруулж буй хүсэлтийн тоо
  diagnoses_total                 — оношийн тоо (AI_DONE | NEEDS_REVIEW | REJECTED)
  diagnosis_confidence            — AI загварын итгэлцлийн тархалт
"""

import time

from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter(
    "http_requests_total",
    "Нийт HTTP хүсэлтийн тоо",
    ["method", "path", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP хүсэлтэд хариу өгөх хугацаа (секунд)",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Яг одоо боловсруулж буй хүсэлтийн тоо",
)
DIAGNOSES = Counter(
    "diagnoses_total",
    "Гаргасан оношийн тоо төлвөөр",
    ["status"],
)
CONFIDENCE = Histogram(
    "diagnosis_confidence",
    "AI загварын итгэлцэл (0–1)",
    buckets=(0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0),
)

# Эдгээр замыг хэмжихгүй — Prometheus-ийн scrape өөрөө графикийг бохирдуулахгүйн тулд
SKIP_PATHS = {"/metrics"}


def _route_path(request: Request) -> str:
    """URL-ийн оронд route-ийн загварыг буцаана (/api/items/5 → /api/items/{id}).

    Ингэснээр label-ийн утгын тоо хязгаартай байна (high cardinality-аас сэргийлнэ).
    """
    route = request.scope.get("route")
    return getattr(route, "path", "unmatched")


async def metrics_middleware(request: Request, call_next):
    """Хүсэлт бүрийн тоо, хугацаа, статус кодыг бүртгэнэ."""
    if request.url.path in SKIP_PATHS:
        return await call_next(request)

    IN_PROGRESS.inc()
    start = time.perf_counter()
    status = "500"  # call_next exception шидвэл 500 гэж тооцно
    try:
        response = await call_next(request)
        status = str(response.status_code)
        return response
    finally:
        path = _route_path(request)
        LATENCY.labels(request.method, path).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, path, status).inc()
        IN_PROGRESS.dec()


def record_diagnosis(status: str, confidence: float | None = None):
    """Оношийн бизнес metric-ийг бүртгэнэ."""
    DIAGNOSES.labels(status).inc()
    if confidence is not None:
        CONFIDENCE.observe(confidence)


def metrics_endpoint() -> Response:
    """Prometheus-ийн text форматаар бүх metric-ийг буцаана."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
