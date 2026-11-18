from fastapi import APIRouter
from pydantic import BaseModel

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

class IngestRequest(BaseModel):
    documentId: str
    workspaceId: str
    filePath: str
    fileName: str

@router.post("/ingest")
async def ingestion_pipeline(payload: IngestRequest): 
    print(f" Received ingestion request for: {payload.fileName}")
    print(f" Document ID: {payload.documentId}")
    print(f" File Path:   {payload.filePath}")
    return {
        "status": "success",
        "documentId": payload.documentId,
        "chunksIndexed": 0, 
        "message": "Document received by AI pipeline",
    }