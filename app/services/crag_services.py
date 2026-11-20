import logging

from app.schemas.readPolicy import ReadRequest, ReadResponse
from app.graphs.crag.graph import crag_graph
from app.graphs.crag.state import CRAGState

logger = logging.getLogger("opscopilot.ai.api.crag")

async def run_crag_pipeline(payload: ReadRequest):
    logger.info(
        f"Executing CRAG for workspace: {payload.workspace_id} | query: {payload.query[:50]}..."
    )
    initial_state: CRAGState = {
        "workspace_id": payload.workspace_id,
        "user_query": payload.query,
        "current_search_query": payload.query,
        "retry_count": 0,
        "max_retries": payload.max_retries,
        "retrieved_documents": [],
        "relevant_documents": [],
        "citations": [],
        "generated_answer": "",
    }
    result = await crag_graph.ainvoke(initial_state)

    return ReadResponse(
        status="success",
        answer=result.get("generated_answer", ""),
        citations=result.get("citations", []),
        retry_count=result.get("retry_count", 0),
        retrieval_quality=result.get("retrieval_quality"),
    )
