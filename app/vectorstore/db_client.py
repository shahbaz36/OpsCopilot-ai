import os
from dotenv import load_dotenv
from pymongo import MongoClient
from app.vectorstore.embedding import (generate_embeddings, embed_query)

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI").replace("<db_password>", os.getenv("MONGODB_PASSWORD"))
client = MongoClient(MONGO_URI)

DB_NAME = "opscopilot_vectors"
COLLECTION_NAME = "document_chunks"

db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# To reset embeddings with completely new Documents
def push_chunks_to_db(chunks: list[dict] = None):
    if chunks is None:
        print("Generating embeddings for all chunks...")
        chunks = generate_embeddings()

    deleted = collection.delete_many({"workspace_id": "default_ws"})
    print(f"Cleared {deleted.deleted_count} stale test chunks.")

    # Insert all embedded chunks
    result = collection.insert_many(chunks)
    print(f"Successfully inserted {len(result.inserted_ids)} chunks into {DB_NAME}.{COLLECTION_NAME}!")


def vector_search(query: str, workspace_id: str = "default_ws", limit: int = 3):
    query_vector = embed_query(query)

    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",                    # Matches your Atlas index name
                "path": "embedding",                        # Vector field
                "queryVector": query_vector,                # 768-dim query vector
                "numCandidates": 50,                        # Internal search pool
                "limit": limit,                             # Top N results
                "filter": {
                    "workspace_id": {"$eq": workspace_id}   # Multi-tenant isolation filter
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "file_name": 1,
                "page_number": 1,
                "chunk_index": 1,
                "text": 1,
                "score": {"$meta": "vectorSearchScore"}     # Cosine similarity score
            }
        }
    ]

    results = list(collection.aggregate(pipeline))
    return results

if __name__ == "__main__":
    push_chunks_to_db()