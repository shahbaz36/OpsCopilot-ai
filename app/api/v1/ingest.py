from fastapi import APIRouter, status, HTTPException
from app.schemas.ingest import IngestRequest, IngestResponse
from pprint import pprint
from app.services.ingest_services import run_ingestion_pipeline

# Ingestion router
router = APIRouter(tags=["Ingestion"])


@router.post(
    "/ingest",
    response_model=IngestResponse,
    status_code=status.HTTP_200_OK,
    summary="Ingest and embed a document into Vector search db",
)

async def ingest_document(payload: IngestRequest):
    try:
        inserted_count = await run_ingestion_pipeline(payload)

        return IngestResponse(
            status="success",
            documentId=payload.documentId,
            chunksIndexed=inserted_count,
            message="Document successfully processed and indexed",
        )

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Ingestion pipeline failed: {str(e)}"
        )
