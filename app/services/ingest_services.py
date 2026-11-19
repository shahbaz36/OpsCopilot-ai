from app.schemas.ingest import IngestRequest
from app.pipelines.extractor import extract_pdf, normalize
from app.pipelines.chunker import chunk_document
from app.vectorstore.embedding import generate_embeddings
from app.vectorstore.db_client import upsert_document_chunks_async
from pathlib import Path

async def run_ingestion_pipeline(payload: IngestRequest) -> int:
    path_obj = Path(payload.filePath)
    if not path_obj.exists():
        raise FileNotFoundError(f"File not found on disk: {payload.filePath}")

    # Unidirectional ETL pipeline
    extracted_pdf = extract_pdf(
        path_obj, payload.fileName, payload.documentId, payload.workspaceId
    )
    normalized_pdf = normalize(extracted_pdf)

    chunks = chunk_document(doc=normalized_pdf)
    if not chunks:
        return 0

    embedded_chunks = await generate_embeddings(chunks)
    inserted_count = await upsert_document_chunks_async(
        workspace_id=payload.workspaceId,
        document_id=payload.documentId,
        chunks=embedded_chunks,
    )

    return inserted_count
