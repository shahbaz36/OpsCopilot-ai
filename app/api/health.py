import time
from datetime import datetime, timezone
from fastapi import APIRouter
from app.core.config import settings
from app.core.database import get_mongo_client
from app.core.gemini import get_gemini_client

router = APIRouter(tags=["Health"])

START_TIME = time.time()


@router.get("/health")
async def health_check():
    """Health check endpoint to verify service readiness and dependencies."""
    now = datetime.now(timezone.utc).isoformat()
    uptime_seconds = round(time.time() - START_TIME, 2)

    db_status = "unknown"
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        db_status = "connected"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    gemini_status = "unconfigured"
    try:
        _ = get_gemini_client()
        gemini_status = "ready"
    except Exception as e:
        gemini_status = f"unhealthy: {str(e)}"

    overall_healthy = db_status == "connected" and gemini_status == "ready"

    return {
        "status": "healthy" if overall_healthy else "degraded",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "timestamp": now,
        "uptime_seconds": uptime_seconds,
        "dependencies": {
            "mongodb": db_status,
            "gemini": gemini_status,
        },
    }
