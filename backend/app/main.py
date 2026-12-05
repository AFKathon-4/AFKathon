import os
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.adaptive import router as adaptive
from app.diagnosis.router import router as diagnosis
from app.knowledge.router import router as knowledge
from app.learning.router import router as learning
from app.navigation.router import router as navigation


def resolve_api_mode() -> str:
    mode = os.getenv("API_MODE", "mock").strip().lower()
    if mode not in {"mock", "live"}:
        raise RuntimeError(f"Unsupported API_MODE '{mode}': expected 'mock' or 'live'")
    return mode


API_MODE = resolve_api_mode()

app = FastAPI(title="Knowledge GPS", version="0.2.0")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "mode": resolve_api_mode(),
        "ai_provider": os.getenv("AI_PROVIDER", "mock").strip().lower(),
        "db_configured": bool(os.getenv("DATABASE_URL", "").strip()),
    }


@app.exception_handler(HTTPException)
def error(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": str(exc.status_code), "message": str(exc.detail)}},
    )


@app.exception_handler(RequestValidationError)
def validation(request, exc):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation", "message": "Invalid request"}},
    )


for router in [knowledge, diagnosis, navigation, learning, adaptive]:
    app.include_router(router, prefix="/api/v1")
