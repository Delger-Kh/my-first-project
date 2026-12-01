"""Лаб 13 — хиймэл ачаалал үүсгэгч.

API руу олон төрлийн хүсэлт дараалан илгээж, Grafana dashboard дээр
real-time өөрчлөлт харагдахыг шалгана.

Ажиллуулах (сонголт 1 — API container дотроос, локал Python шаардахгүй):
    docker compose exec api python scripts/load_test.py

Ажиллуулах (сонголт 2 — өөрийн компьютерээс, httpx суусан байх ёстой):
    python scripts/load_test.py --url http://localhost:3000 --duration 120 --workers 8

Хүсэлтийн холимог:
    GET  /api/diseases, /health, /api/diagnoses      → 200
    POST /api/diagnoses (зөв зураг)                  → 201 (AI_DONE / NEEDS_REVIEW)
    POST /api/diagnoses (хэт жижиг зураг)            → 422 (REJECTED)
    GET  /random-missing-page                        → 404
"""

import argparse
import os
import random
import threading
import time
from collections import Counter

import httpx

PLANTS = ["Улаан лооль", "Өргөст хэмх", "Төмс", "Лууван", "Байцаа", "Сарнай"]


def good_image():
    """1KB-аас том санамсаргүй "зураг" — hash өөр тул онош ч өөр гарна.

    Лаб 12-ын шалгалтыг давахын тулд JPEG-ийн гарын үсгээр (FF D8 FF) эхэлнэ.
    """
    return b"\xff\xd8\xff\xe0" + os.urandom(random.randint(2048, 8192))


def one_request(client):
    """Жинтэй санамсаргүй сонголтоор нэг хүсэлт илгээж статус кодыг буцаана."""
    roll = random.random()
    if roll < 0.30:
        r = client.get("/api/diseases")
    elif roll < 0.45:
        r = client.get("/health")
    elif roll < 0.60:
        r = client.get("/api/diagnoses")
    elif roll < 0.88:
        r = client.post(
            "/api/diagnoses",
            data={"plant_name": random.choice(PLANTS)},
            files={"image": ("leaf.jpg", good_image(), "image/jpeg")},
        )
    elif roll < 0.95:
        r = client.post(
            "/api/diagnoses",
            data={"plant_name": random.choice(PLANTS)},
            files={"image": ("blurry.jpg", b"x" * 100, "image/jpeg")},  # хэт жижиг
        )
    else:
        r = client.get(f"/missing-page-{random.randint(1, 999)}")
    return r.status_code


def worker(url, stop_at, delay, stats, lock):
    """stop_at хүртэл тасралтгүй хүсэлт илгээнэ."""
    with httpx.Client(base_url=url, timeout=10) as client:
        while time.time() < stop_at:
            try:
                code = one_request(client)
            except httpx.HTTPError:
                code = "error"
            with lock:
                stats[code] += 1
            time.sleep(delay * random.uniform(0.5, 1.5))


def main():
    """Командын мөрийн аргументаар ачааллын тестийг ажиллуулна."""
    parser = argparse.ArgumentParser(description="Plant API ачааллын тест (Лаб 13)")
    parser.add_argument("--url", default="http://localhost:3000", help="API хаяг")
    parser.add_argument("--duration", type=int, default=120, help="хэдэн секунд ажиллах")
    parser.add_argument("--workers", type=int, default=8, help="зэрэг ажиллах thread-ийн тоо")
    parser.add_argument("--delay", type=float, default=0.3, help="хүсэлт хоорондын завсар (сек)")
    args = parser.parse_args()

    stats, lock = Counter(), threading.Lock()
    stop_at = time.time() + args.duration
    threads = [
        threading.Thread(
            target=worker, args=(args.url, stop_at, args.delay, stats, lock), daemon=True
        )
        for _ in range(args.workers)
    ]
    approx = args.workers / args.delay
    print(f"{args.url} руу {args.duration} сек, {args.workers} worker (~{approx:.0f} req/s)...")
    for t in threads:
        t.start()

    start = time.time()
    try:
        while any(t.is_alive() for t in threads):
            time.sleep(5)
            with lock:
                total = sum(stats.values())
                summary = dict(sorted(stats.items(), key=lambda kv: str(kv[0])))
            rate = total / (time.time() - start)
            print(f"  {int(time.time() - start):>4}s  нийт={total}  {rate:.1f} req/s  {summary}")
    except KeyboardInterrupt:
        print("Зогсоолоо.")
    print("Дууслаа. Grafana: http://localhost:3001  ·  Alerts: http://localhost:9090/alerts")


if __name__ == "__main__":
    main()
