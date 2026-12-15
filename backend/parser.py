import io
import pdfplumber


class OCRError(Exception):
    pass


def extract_text_from_pdf(data: bytes) -> str:
    """PDF ичиндеги текстти алат. Сүрөттөн түзүлгөн PDF үчүн ката кайтарат."""
    lines = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                lines.append(text)
    result = "\n".join(lines).strip()
    if not result:
        raise OCRError("В PDF не найден текст (возможно, это скан)")
    return result
cat << 'EOF' > main.py
from typing import Literal

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from db import get_conn, init_db
from parser import OCRError, extract_text_from_pdf

app = FastAPI(title="Smart Estimate")

# Фронтенд башка портто иштейт, ошондуктан CORS керек
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

# ВРЕМЕННЫЕ коэффициенттер, кийин алмаштырасыз
LEVEL_COEF = {"economy": 0.65, "standard": 1.0, "premium": 1.6}


class EstimateRequest(BaseModel):
    area_m2: float = Field(gt=0)
    level: Literal["economy", "standard", "premium"] = "standard"


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/sections")
def sections():
    conn = get_conn()
    try:
        rows = conn.execute("SELECT code, name FROM sections").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.post("/estimate")
def estimate(req: EstimateRequest):
    conn = get_conn()
    try:
        rows = conn.execute("""
            SELECT s.code, s.name, p.min_per_m2, p.max_per_m2
            FROM sections s
            JOIN price_ranges p ON p.section = s.code
            WHERE p.level = 'standard'
        """).fetchall()
    finally:
        conn.close()

    k = LEVEL_COEF[req.level]
    items, total_min, total_max = [], 0, 0
    for r in rows:
        lo = round(r["min_per_m2"] * req.area_m2 * k)
        hi = round(r["max_per_m2"] * req.area_m2 * k)
        items.append({
            "section": r["code"],
            "name": r["name"],
            "min": lo,
            "max": hi,
        })
        total_min += lo
        total_max += hi

    reserve_min = round(total_min * 0.10)
    reserve_max = round(total_max * 0.15)

    return {
        "area_m2": req.area_m2,
        "level": req.level,
        "items": items,
        "reserve": {"min": reserve_min, "max": reserve_max},
        "total": {
            "min": total_min + reserve_min,
            "max": total_max + reserve_max,
        },
    }


@app.post("/check-estimate")
async def check_estimate(
    file: UploadFile = File(...),
    area_m2: float = Form(...),
    level: str = Form("standard"),
):
    data = await file.read()

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "code": "UNSUPPORTED_FORMAT",
                "message": "Пока поддерживается только PDF",
            },
        )
    try:
        text = extract_text_from_pdf(data)
    except OCRError as e:
        return JSONResponse(
            status_code=422,
            content={
                "status": "error",
                "code": "OCR_FAILED",
                "message": str(e),
            },
        )

    # Убактылуу: кийинки кадамдарда бул жерге талдоо жана текшерүү кошулат
    return {"status": "ok", "raw_text": text}
