from app.graphs.crag.state import CRAGState
from app.vectorstore.db_client import vector_search

async def retrieve_documents(state: CRAGState) -> dict: 
    query = state.get("current_search_query") or state.get("user_query")
    workspace_id = state.get("workspace_id", "default_ws")
    
    result =await vector_search(query=query, workspace_id=workspace_id)
    return {'retrieved_documents': result}

    