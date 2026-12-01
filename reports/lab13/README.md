# Лаб 13 — Prometheus, Grafana ашиглан хяналтын самбар байгуулах

**Систем:** Ургамлын өвчин илрүүлэх системийн backend API (FastAPI + PostgreSQL)
**Хэрэгсэл:** Prometheus v3.5, Grafana 12.1, Docker Compose, `prometheus-client` (Python)

## Архитектур

```
 load_test.py ──HTTP──▶  plant-api :3000  ──/metrics──▶  Prometheus :9090  ──PromQL──▶  Grafana :3001
                          (FastAPI)          scrape 5s     + alert_rules.yml            dashboard
                              │
                          PostgreSQL :5432
```

## Хийсэн ажил (алхам бүрээр)

| № | Алхам | Файл |
|---|-------|------|
| 1 | Prometheus, Grafana сервисийг compose-д нэмсэн | `docker-compose.yml` |
| 2 | `/metrics` endpoint + middleware (хүсэлт бүрийн тоо, хугацаа) | `src/metrics.py`, `src/api.py` |
| 3 | `api:3000/metrics`-ийг scrape target болгосон (5 сек) | `monitoring/prometheus/prometheus.yml` |
| 4 | Бүх сервисийг `docker compose up -d --build`-ээр асаана | — |
| 5 | localhost:9090 → Status → Targets дээр `plant-api` **UP** | — |
| 6 | Prometheus datasource автоматаар нэмэгдэнэ (provisioning) | `monitoring/grafana/provisioning/datasources/` |
| 7 | 10 panel-тай dashboard автоматаар ачаалагдана | `monitoring/grafana/dashboards/plant-api.json` |
| 8 | 4 alert rule (threshold) | `monitoring/prometheus/alert_rules.yml` |

## Цуглуулж буй metric-ууд

| Metric | Төрөл | Утга |
|--------|-------|------|
| `http_requests_total{method,path,status}` | Counter | Нийт хүсэлтийн тоо |
| `http_request_duration_seconds` | Histogram | Хариу өгөх хугацаа → p50/p95/p99 |
| `http_requests_in_progress` | Gauge | Яг одоо боловсруулж буй хүсэлт |
| `diagnoses_total{status}` | Counter | Онош: AI_DONE / NEEDS_REVIEW / REJECTED |
| `diagnosis_confidence` | Histogram | AI загварын итгэлцлийн тархалт |

`path` label-д бодит URL биш route-ийн загварыг (`/api/diagnoses`) бичдэг тул мэдэгдэхгүй
URL бүр шинэ time series үүсгэхгүй (`unmatched` гэж нэгтгэгдэнэ).

## Dashboard panel-ууд

1. **API төлөв** (UP/DOWN) · 2. **Хүсэлт / сек** · 3. **p95 хариу өгөх хугацаа** · 4. **Нийт хүсэлт** · 5. **Алдааны хувь**
6. **Хүсэлтийн тоо endpoint-оор** (график) · 7. **Хариу өгөх хугацаа p50/p95/p99** (0.5s threshold шугамтай)
8. **HTTP статус код** (stacked) · 9. **Онош төлвөөр** (donut) · 10. **Боловсруулж буй хүсэлт**

## Alert rule-ууд

| Alert | Нөхцөл (threshold) | Хүнд байдал |
|-------|--------------------|-------------|
| `PlantApiDown` | `up == 0`, 30 сек | critical |
| `HighRequestRate` | > 5 req/s, 30 сек | warning |
| `HighResponseTime` | p95 > 0.5 сек, 1 мин | warning |
| `HighErrorRate` | 5xx > 5%, 1 мин | critical |

**Шалгах:**
- `docker compose exec api python scripts/load_test.py` → ~25 req/s → `HighRequestRate` Pending → **Firing**
- `docker compose stop api` → 30 сек дараа `PlantApiDown` **Firing** → `docker compose start api`

## Хиймэл ачаалал

`scripts/load_test.py` нь 8 thread-ээр 2 минут хүсэлт илгээнэ: жагсаалт авах (200), онош үүсгэх (201),
тодорхойгүй зураг (422), байхгүй хуудас (404). Dashboard 5 сек тутам шинэчлэгдэж график real-time өсөх нь харагдана.

## Screenshot-ууд

> Доорх зургуудыг өөрийн компьютер дээр авч энэ хавтсанд хадгална.

- `targets.png` — Prometheus → Status → Targets (`plant-api` UP)
- `dashboard.png` — Grafana dashboard, load test ажиллаж байх үед
- `alert.png` — Prometheus → Alerts (`HighRequestRate` Firing)

<!-- ![Targets](targets.png) -->
<!-- ![Dashboard](dashboard.png) -->
<!-- ![Alert](alert.png) -->

## Товч тайлбар (deliverable)

Ургамлын өвчин илрүүлэх системийн API-д `prometheus-client` сангаар `/metrics` endpoint нэмж,
хүсэлтийн тоо, хариу өгөх хугацаа, статус код, оношийн төлөв гэсэн metric-уудыг экспортолсон.
Docker Compose-оор API, PostgreSQL, Prometheus, Grafana дөрвөн сервисийг нэг дор ажиллуулдаг.
Prometheus API-г 5 секунд тутам scrape хийж, 4 alert rule-ийг шалгадаг. Grafana-ийн datasource ба
10 panel-тай dashboard нь provisioning-оор автоматаар үүсдэг тул `docker compose up` хийхэд л бэлэн болно.
Хиймэл ачааллын скрипт ажиллуулахад dashboard дээр хүсэлтийн тоо, хугацаа real-time өөрчлөгдөж,
5 req/s threshold хэтэрмэгц `HighRequestRate` alert Firing төлөвт шилжсэн.
