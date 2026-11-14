from app.graphs.crag.state import CRAGState
from typing import Literal

def route_after_grading(state: CRAGState) -> Literal["rewrite_query", "generate_grounded_answer"]:
    """Conditional edge for routing based on graded retrieval."""
    retrieval_quality = state.get("retrieval_quality", "insufficient")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 2)
   
    if retrieval_quality != "sufficient" and retry_count < max_retries:
        return "rewrite_query"
        
    return "generate_grounded_answer"