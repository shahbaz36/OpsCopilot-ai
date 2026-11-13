import os
from pprint import pprint
from dotenv import load_dotenv
from google import genai
from google.genai import types
from app.pipelines import chunker

load_dotenv()
MODEL_ID = "gemini-embedding-2"
EMBEDDING_DIM = 768


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is missing")
    return genai.Client(api_key=api_key)


def generate_embeddings(all_chunks: list[dict] = None, batch_size: int = 64) -> list[dict]:
    if all_chunks is None:
        all_chunks = chunker.chunker()

    if not all_chunks:
        return []

    client = get_client()

    # Process in batches of 64 to stay safely within Gemini request limits
    for i in range(0, len(all_chunks), batch_size):
        batch = all_chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]

        # BUG: This was the bug only 1 embedding was generated for whole texts array!
        # result = client.models.embed_content(
        #     model=MODEL_ID,
        #     contents=texts,
        #     config=types.EmbedContentConfig(
        #         output_dimensionality=EMBEDDING_DIM,
        #         task_type="RETRIEVAL_DOCUMENT"
        #     )
        # )

        # BUG FIX: Wrapped Contents
        wrapped_contents = [
            types.Content(parts=[types.Part.from_text(text=t)]) for t in texts
        ]

        result = client.models.embed_content(
            model=MODEL_ID,
            contents=wrapped_contents,
            config=types.EmbedContentConfig(
                output_dimensionality=EMBEDDING_DIM,
                task_type="RETRIEVAL_DOCUMENT"
            )
        )

        for chunk, emb in zip(batch, result.embeddings):
            chunk["embedding"] = emb.values

    return all_chunks


def embed_query(query: str) -> list[float]:
    """Embeds a single search query for vector retrieval in CRAG."""
    if not query or not query.strip():
        raise ValueError("Query string cannot be empty")

    client = get_client()
    result = client.models.embed_content(
        model=MODEL_ID,
        contents=query,
        config=types.EmbedContentConfig(
            output_dimensionality=EMBEDDING_DIM,
            task_type="RETRIEVAL_QUERY"
        )
    )
    return result.embeddings[0].values


if __name__ == "__main__":
    embedded = generate_embeddings()
    print(f"Total embedded chunks: {len(embedded)}")
    print(f"Sample vector dimension: {len(embedded[0]['embedding'])}")
    
    query_vector = embed_query("What is the refund policy for Annual Pro plans?")
    print(f"Query vector dimension: {len(query_vector)}")