from app.graphs.crag.state import CRAGState
from app.vectorstore.db_client import vector_search


async def retrieve_documents(state: CRAGState) -> dict:
    query = state.get("current_search_query") or state.get("user_query")
    workspace_id = state.get("workspace_id", "default_ws")

    results = await vector_search(query=query, workspace_id=workspace_id, limit=8)

    seen = set()
    unique_results = []
    for doc in results:
        key = (doc.get("file_name"), doc.get("page_number"), doc.get("chunk_index"))
        if key not in seen:
            seen.add(key)
            unique_results.append(doc)

    return {"retrieved_documents": unique_results}