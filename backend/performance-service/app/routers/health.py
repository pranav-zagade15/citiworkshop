from fastapi import APIRouter

from app.db import database_summary

router = APIRouter(tags=["health"])


@router.get("/")
def root():
    return {"service": "performance-service", "status": "ok"}


@router.get("/health")
def health():
    try:
        return {"service": "performance-service", "database": "ok", "summary": database_summary()}
    except Exception as exc:
        return {"service": "performance-service", "database": "unavailable", "message": str(exc)}
