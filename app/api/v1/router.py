from fastapi import APIRouter
from pydantic import BaseModel
from app.api.v1.ingest import router as ingest_router
from app.api.v1.crag import router as crag_router
from app.api.v1.triage import router as triage_router

router = APIRouter(prefix="/v1")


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
