import hmac
from fastapi import APIRouter, Depends, Header, HTTPException, status
from app.core.config import settings
from app.api.v1.ingest import router as ingest_router
from app.api.v1.crag import router as crag_router
from app.api.v1.triage import router as triage_router


def verify_internal_secret(
    x_internal_secret: str | None = Header(default=None, alias="X-Internal-Secret"),
) -> None:
    expected = (settings.INTERNAL_API_SECRET or "").strip()
    if not expected:
        if (settings.APP_ENV or "").lower() == "production":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="INTERNAL_API_SECRET is not configured.",
            )
        return

    if not x_internal_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing internal service secret.",
        )

    if not hmac.compare_digest(x_internal_secret, expected):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid internal service secret.",
        )


router = APIRouter(prefix="/v1", dependencies=[Depends(verify_internal_secret)])


@router.get("/")
async def api_root():
    return {
        "message": "OpsCopilot AI API v1 ready",
        "endpoints": [
            "/v1/chat/crag (upcoming)",
            "/v1/ingest (upcoming)",
            "/v1/workflows/triage (upcoming)",
        ],
    }


router.include_router(ingest_router)
router.include_router(crag_router, prefix="/chat")
router.include_router(triage_router, prefix="/chat")
