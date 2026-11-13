import os
from dotenv import load_dotenv
from pymongo import MongoClient
from app.vectorstore.embedding import generate_embeddings

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI").replace("<db_password>", os.getenv("MONGODB_PASSWORD"))
client = MongoClient(MONGO_URI)

DB_NAME = "opscopilot_vectors"
COLLECTION_NAME = "document_chunks"

def push_chunks_to_db(chunks: list[dict] = None):
    if chunks is None:
        print("Generating embeddings for all chunks...")
        chunks = generate_embeddings()

    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    deleted = collection.delete_many({"workspace_id": "default_ws"})
    print(f"Cleared {deleted.deleted_count} stale test chunks.")

    # Insert all embedded chunks
    result = collection.insert_many(chunks)
    print(f"Successfully inserted {len(result.inserted_ids)} chunks into {DB_NAME}.{COLLECTION_NAME}!")

if __name__ == "__main__":
    push_chunks_to_db()