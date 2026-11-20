from typing import TypedDict, List, Dict, Any


class CRAGState(TypedDict, total=False):
    workspace_id: str
    user_query: str
    current_search_query: str
    retrieved_documents: List[Dict[str, Any]]
    relevant_documents: List[Dict[str, Any]]
    retrieval_quality: str
    retry_count: int
    max_retries: int
    generated_answer: str
    citations: List[Dict[str, Any]]
