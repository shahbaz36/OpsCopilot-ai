from fastapi import APIRouter, status, HTTPException
from app.schemas.ingest import IngestRequest, IngestResponse
from pathlib import Path
from pprint import pprint
from app.pipelines.extractor import extract_pdf, normalize
from app.pipelines.chunker import chunk_document
from app.vectorstore.embedding import generate_embeddings
from app.vectorstore.db_client import upsert_document_chunks_async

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
            raise FileNotFoundError(f"File not found on disk: {payload.filePath}")

        # Unidirectional ETL pipeline
        extracted_pdf = extract_pdf(
            path_obj, payload.fileName, payload.documentId, payload.workspaceId
        )
        normalized_pdf = normalize(extracted_pdf)

        inserted_count = 0
        chunks = chunk_document(doc=normalized_pdf)
        if not chunks:
            return IngestResponse(
                status="success",
                documentId=payload.documentId,
                chunksIndexed=0,
                message="No extractable text found in document",
            )

        embedded_chunks = await generate_embeddings(chunks)
        inserted_count = await upsert_document_chunks_async(
            workspace_id=payload.workspaceId,
            document_id=payload.documentId,
            chunks=embedded_chunks,
        )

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
