import asyncio
from typing import List, Dict, Any
from app.vectorstore.embedding import generate_embeddings, embed_query
from app.core.config import settings
from app.core.database import get_collection

DB_NAME = settings.MONGODB_DATABASE
COLLECTION_NAME = settings.MONGODB_COLLECTION
# collection = db[COLLECTION_NAME]

# To reset embeddings with completely new Documents
# async def push_chunks_to_db(chunks: list[dict] = None):
#     if chunks is None:
#         print("Generating embeddings for all chunks...")
#         chunks = generate_embeddings()

#     deleted = collection.delete_many({"workspace_id": "default_ws"})
#     print(f"Cleared {deleted.deleted_count} stale test chunks.")

#     # Insert all embedded chunks
#     result = collection.insert_many(chunks)
#     print(f"Successfully inserted {len(result.inserted_ids)} chunks into {DB_NAME}.{COLLECTION_NAME}!")


def upsert_document_chunks(
    workspace_id: str,
    document_id: str,
    chunks: List[Dict[str, Any]],
) -> int:
    """Synchronous MongoDB operations (runs in worker thread)."""
    collection = get_collection(
        collection_name=settings.MONGODB_COLLECTION,
        db_name=settings.MONGODB_DATABASE,
    )
    # 1. Delete previous chunks belonging to THIS specific document
    deleted = collection.delete_many(
        {
            "workspace_id": workspace_id,
            "document_id": document_id,
        }
    )

    if deleted.deleted_count > 0:
        print(f"Deleted {deleted.deleted_count} stale chunks for doc: {document_id}")
    # 2. Insert new embedded chunks
    if not chunks:
        return 0
    result = collection.insert_many(chunks)
    print(
        f"Successfully inserted {len(result.inserted_ids)} chunks for doc: {document_id}"
    )
    return len(result.inserted_ids)


async def upsert_document_chunks_async(
    workspace_id: str,
    document_id: str,
    chunks: List[Dict[str, Any]],
) -> int:
    """
    Async interface for FastAPI: Upsert document chunks to Vector store
    """
    return await asyncio.to_thread(
        upsert_document_chunks,
        workspace_id=workspace_id,
        document_id=document_id,
        chunks=chunks,
    )


async def vector_search(query: str, workspace_id: str = "default_ws", limit: int = 3):
    query_vector = await embed_query(query)
    collection = get_collection(settings.MONGODB_COLLECTION, settings.MONGODB_DATABASE)
    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",  # Matches your Atlas index name
                "path": "embedding",  # Vector field
                "queryVector": query_vector,  # 768-dim query vector
                "numCandidates": 50,  # Internal search pool
                "limit": limit,  # Top N results
                "filter": {
                    "workspace_id": {
                        "$eq": workspace_id
                    }  # Multi-tenant isolation filter
                },
            }
        },
        {
            "$project": {
                "_id": 0,
                "file_name": 1,
                "page_number": 1,
                "chunk_index": 1,
                "text": 1,
                "score": {"$meta": "vectorSearchScore"},  # Cosine similarity score
            }
        },
    ]

    results = await asyncio.to_thread(lambda: list(collection.aggregate(pipeline)))
    return results


# if __name__ == "__main__":
#     push_chunks_to_db()
