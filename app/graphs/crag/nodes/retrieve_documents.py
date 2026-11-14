from app.graphs.crag.state import CRAGState
from app.vectorstore.db_client import vector_search

def retrieve_documents(state: CRAGState) -> dict: 
    result = vector_search(query = state['current_search_query'], workspace_id = state['workspace_id'])
    return {'retrieved_documents': result}

    