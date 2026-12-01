"""Ургамлын өвчин илрүүлэх систем — мобайл апп-ын backend REST API (Лаб 8: Docker).

Flutter мобайл апп энэ API руу HTTP/JSON хүсэлт илгээнэ:
  GET  /api/diseases          — өвчний жагсаалт (мэдлэгийн сан)
  POST /api/diagnoses         — навчны зураг илгээж онош авах
  GET  /api/diagnoses         — оношийн түүх
  GET  /health                — сервер ба өгөгдлийн сангийн төлөв
  GET  /metrics               — Prometheus metrics (Лаб 13)
"""

import hashlib
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from sqlalchemy import select, text

from app import APP_NAME
from db import Diagnosis, Disease, SessionLocal, db_kind, init_db
from metrics import metrics_endpoint, metrics_middleware, record_diagnosis
from validation import MAX_IMAGE_BYTES, validate_image_upload

VERSION = "1.1"
CONFIDENCE_THRESHOLD = 0.70  # Лаб 5: үүнээс бага бол агрономич хянана


@asynccontextmanager
async def lifespan(_app):
    """Сервер асахад өгөгдлийн санг бэлдэнэ."""
    init_db()
    print(f"{APP_NAME} API ажиллаж байна · өгөгдлийн сан: {db_kind()}", flush=True)
    yield


app = FastAPI(
    title="Ургамлын өвчин илрүүлэх систем — API",
    description="Flutter мобайл апп-д зориулсан backend (FastAPI + PostgreSQL, Docker-т ажиллана).",
    version=VERSION,
    lifespan=lifespan,
)

# Лаб 13: хүсэлт бүрийн тоо, хугацааг Prometheus metric болгон бүртгэнэ
app.middleware("http")(metrics_middleware)
app.add_api_route("/metrics", metrics_endpoint, methods=["GET"], include_in_schema=False)


def predict(image_bytes: bytes):
    """AI загварын түр орлуулагч (stub).

    Жинхэнэ CNN загвар (жишээ нь MobileNetV2) холбогдох хүртэл зургийн hash-аас
    тогтвортой үр дүн гаргана: нэг зураг үргэлж нэг онош өгнө.
    """
    digest = hashlib.sha256(image_bytes).digest()
    codes = sorted(["powdery_mildew", "leaf_spot", "rust"])
    disease_code = codes[digest[0] % len(codes)]
    confidence = round(0.55 + (digest[1] / 255) * 0.44, 2)  # 0.55 – 0.99
    return disease_code, confidence


@app.get("/health")
def health():
    """Сервер ба өгөгдлийн сан ажиллаж байгааг шалгана."""
    with SessionLocal() as session:
        session.execute(text("SELECT 1"))
    return {"status": "ok", "version": VERSION, "database": db_kind()}


@app.get("/api/diseases")
def list_diseases():
    """Мэдлэгийн сан дахь бүх өвчнийг эмчилгээний хамт буцаана."""
    with SessionLocal() as session:
        rows = session.scalars(select(Disease).order_by(Disease.code)).all()
        return [{"code": d.code, "name": d.name, "treatment": d.treatment} for d in rows]


@app.post("/api/diagnoses", status_code=201)
async def create_diagnosis(plant_name: str = Form(...), image: UploadFile = File(...)):
    """Навчны зургийг хүлээн авч онош гаргаад, өгөгдлийн санд хадгална."""
    # Лаб 12: 5 MB + 1 байтаас илүүг уншихгүй — асар том файл санах ойг дүүргэхгүй
    data = await image.read(MAX_IMAGE_BYTES + 1)
    # Файлын агуулгыг (magic bytes) шалгана; нэр, content-type-д итгэхгүй
    is_valid, error = validate_image_upload(image.filename, image.content_type, data)
    if not is_valid:
        record_diagnosis("REJECTED")
        raise HTTPException(status_code=422, detail=error)

    disease_code, confidence = predict(data)
    status = "AI_DONE" if confidence >= CONFIDENCE_THRESHOLD else "NEEDS_REVIEW"
    record_diagnosis(status, confidence)

    with SessionLocal() as session:
        disease = session.get(Disease, disease_code)
        diagnosis = Diagnosis(
            plant_name=plant_name,
            image_filename=image.filename or "leaf.jpg",
            disease_code=disease_code,
            confidence=confidence,
            status=status,
        )
        session.add(diagnosis)
        session.commit()
        return {
            "id": diagnosis.id,
            "plant_name": plant_name,
            "disease": disease.name,
            "confidence": confidence,
            "status": status,
            "treatment": disease.treatment,
            "message": "Агрономич хянах болно" if status == "NEEDS_REVIEW" else "AI онош бэлэн",
        }


@app.get("/api/diagnoses")
def list_diagnoses():
    """Оношийн түүхийг шинээс нь эхлэн буцаана."""
    with SessionLocal() as session:
        rows = session.scalars(select(Diagnosis).order_by(Diagnosis.id.desc())).all()
        return [
            {
                "id": d.id,
                "plant_name": d.plant_name,
                "disease_code": d.disease_code,
                "confidence": d.confidence,
                "status": d.status,
                "created_at": d.created_at.isoformat(),
            }
            for d in rows
        ]
