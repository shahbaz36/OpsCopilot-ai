from fastapi import APIRouter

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
