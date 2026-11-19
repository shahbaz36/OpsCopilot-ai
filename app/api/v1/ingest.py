from fastapi import APIRouter, status, HTTPException
from app.schemas.ingest import IngestRequest, IngestResponse
from pathlib import Path
from pprint import pprint
from app.pipelines.extractor import extract_pdf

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
        path_obj = Path(payload.filePath)
        if not path_obj.exists():
            raise FileNotFoundError(f"File not found on disk: {file_path}")

        extracted_pdf = extract_pdf(
            path_obj, payload.fileName, payload.documentId, payload.workspaceId
        )

        pprint(extracted_pdf)
    except FileNotFoundError as e:
        print(e)
    except Exception as e:
        print(e)
