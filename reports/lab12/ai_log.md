# Лаб 12 — AI ашиглалтын тэмдэглэл

- **Хэрэгсэл:** Claude (claude.ai) — prompt бүрийг тусдаа шинэ чатад өгсөн
- **Огноо:** 2026-12-01
- **Даалгавар:** `validate_image_upload()` — навчны зургийн upload validation (`src/api.py`-ийн `create_diagnosis` доторх шалгалтыг тусдаа функц болгох)
- **Review, засвар:** Claude-ийн тусламжтайгаар хийж, бүх засварыг тест, pylint, CI-аар баталгаажуулсан

---

## 1. Ерөнхий prompt

**Prompt:**
```
check if uploaded file is an image
```

**AI-ийн хариу (өөрчлөлтгүй):**

> I don't see a file in this conversation. Nothing came through with your message, so the upload may have failed. Try attaching it again and I'll check it.
>
> If you meant code that checks whether a file a user uploads is an image, this Python version reads the file's actual bytes instead of trusting its name or extension:
>
> ```python
> from PIL import Image
>
> def is_image(path):
>     try:
>         with Image.open(path) as img:
>             img.verify()  # checks the file is a real, readable image
>         return True
>     except Exception:
>         return False
> ```
>
> Tell me your language or framework (Node/Express, Django, a browser `<input type="file">`, etc.) and I can write a version that fits.

**Ажиглалт:** AI даалгаврыг «хавсаргасан файлыг шалга» гэж буруу ойлгосон. Хэл, framework-ийг таамаглаж (Python + Pillow) хариулаад, дараа нь асуусан. Pillow төслийн хамааралд байхгүй, оролт нь дискэн дээрх зам, `except Exception` бүх алдааг нууна, хэмжээний хязгаар, тест байхгүй.

---

## 2. Тодорхой prompt

**Prompt:**
```
Python 3.12, FastAPI project. In src/api.py the image upload check is inline
inside create_diagnosis. Write a pure function in src/validation.py:

validate_image_upload(filename: str | None, content_type: str | None,
                      data: bytes) -> tuple[bool, str]

Rules:
- allowed formats: JPEG, PNG, WEBP — check the real file signature (magic bytes),
  not only the extension or content-type
- size: at least 1024 bytes, at most 5 MB
- None or empty input → (False, error), never raise an exception
- error messages in Mongolian; on success return (True, "")
Security: do not trust filename or content_type sent by the client;
no external libraries (no Pillow).
Style: type hints, docstrings, must pass pylint with max-line-length=100.
Also show how create_diagnosis should call it, and write pytest tests in
tests/test_validation.py using Arrange-Act-Assert: 2 valid images (JPEG, PNG),
3 edge cases (empty, 1023 bytes, over 5 MB), 1 fake image (.jpg name, text content).
```

**AI-ийн хариу:**
- Код: `reports/lab12/ai_original_validation.py`, `reports/lab12/ai_original_test_validation.py` (AI-ийн анхны хувилбар, өөрчлөлтгүй)
- AI-ийн тайлбарын гол хэсгүүд:
  - «All 6 tests pass, and pylint with `--max-line-length=100` scores both files 10.00/10. I ran them on Python 3.13.»
  - Magic bytes: JPEG `FF D8 FF`; PNG гарын үсэг + `IHDR`; WEBP `RIFF` + 4 байт + `WEBP` + `VP8 `/`VP8L`/`VP8X`.
  - Файлын нэр, content_type нь зөвхөн татгалзаж чадна, хэзээ ч зөвшөөрөхгүй; `application/octet-stream`-ийг зөвшөөрнө.
  - «I don't have your `src/api.py`, so match the parameter names to yours» гэж `create_diagnosis`-ийн жишээг `@app.post("/diagnosis")`, HTTP 400, `image.read(MAX_IMAGE_BYTES + 1)`-тэй өгсөн.
  - «I added empty `src/__init__.py` and `tests/__init__.py`, and the tests import `from src.validation import ...`.»
  - «Not covered by the 6 tests: WEBP, `None` data, and the filename/content-type rejections. I checked these by hand...»

---

## 3. Харьцуулалт

| | Ерөнхий prompt | Тодорхой prompt |
|---|---|---|
| Даалгаврыг ойлгосон байдал | Буруу («файл ирсэнгүй») | Зөв |
| Хэл, framework | Таамагласан | Python 3.12, FastAPI |
| Шалгах арга | Pillow (гадаад сан) | Magic bytes, гадаад сангүй |
| Хэмжээний хязгаар | Байхгүй | 1 KB – 5 MB |
| Алдааны боловсруулалт | `except Exception` | Exception шидэхгүй, монгол мессеж |
| Тест | Байхгүй | 6 тест |
| Төсөлд нийцсэн эсэх | — | Хэсэгчлэн: `api.py`-г хараагүй тул импорт, endpoint, HTTP кодыг таамагласан |

**Сургамж:** prompt-д технологи, дүрэм, аюулгүй байдлын нөхцлийг заахад хариу эрс сайжирсан. Гэхдээ төслийн контекстийг (одоогийн код, импортын хэв маяг) оруулаагүй тул AI таамаглал хийсэн.

---

## 4. Review тэмдэглэл

Дэлгэрэнгүйг `reports/lab12/review.md`-ээс үзнэ үү. Товчоор:

1. `from src.validation` импорт → pylint 9.83 (`E0401`), CI унана; Docker дотор `ModuleNotFoundError`.
2. `create_diagnosis`-ийн жишээ: HTTP 400 (одоо 422), endpoint `/diagnosis`, `plant_name` алга.
3. Холбосны дараа хуучин хоёр API тест унасан (`assert 422 == 201`), учир нь тестийн хуурамч зураг JPEG гарын үсэггүй байсан.
4. WEBP, хязгаарын яг утга, `None`, `.php`, `text/html` тохиолдлуудад тест байхгүй.

Функцийн логик зөв гарсан: 15 хилийн тохиолдлыг гараар шалгахад бүгд зөв ажилласан.

---

## 5. Засвар ба эцсийн хувилбар

| Юу | AI-ийн хувилбар | Эцсийн хувилбар |
|---|---|---|
| Импорт | `from src.validation`, `__init__.py` | `from validation` (төслийн хэв маяг) |
| `api.py`-д холбох | 400, `/diagnosis`, `plant_name`-гүй | 422, `/api/diagnoses`, `plant_name`-тэй; `MIN_IMAGE_BYTES` давхардлыг устгасан |
| `tests/test_api.py` | — | `fake_image()` JPEG гарын үсэгтэй болсон + 1 integration тест |
| `tests/test_validation.py` | 6 тест | 12 тест (+WEBP, WAV, хязгаарын утга, `None`, `.php`, `text/html`) |

**Үлдээсэн зүйл:** `validation.py`-ийн логикийг өөрчлөлгүй үлдээсэн, учир нь тестээр зөв гэж батлагдсан.

**Баталгаажуулалт:**
- Локал (Mac, Python 3.13): `pytest` 28 passed; `pylint src tests/*.py` 10.00/10. Локал Python-д өөр сангийн `tests` package нэр давхцсан тул pylint-д файлуудыг шууд заасан.
- GitHub CI (PR, Python 3.12): All checks have passed, `build-and-test` 33 секундэд амжилттай. Дараа нь `main` руу merge хийсэн.
