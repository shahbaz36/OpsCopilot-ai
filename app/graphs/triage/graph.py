from langgraph.graph import StateGraph, START, END
# from langgraph.checkpoint.memory import MemorySaver

from langgraph.checkpoint.mongodb import MongoDBSaver
from app.core.database import get_mongo_client
from app.core.config import settings

from app.graphs.triage.state import TriageState
from app.graphs.triage.nodes.draft_response import draft_response
from app.graphs.triage.nodes.evaluate_policy import evaluate_policy
from app.graphs.triage.nodes.extract_and_classify import extract_and_classify
from app.graphs.triage.nodes.human_review_interrupt import human_review_interrupt
from app.graphs.triage.nodes.finalize_action import finalize_action

workflow = StateGraph(TriageState)

workflow.add_node("extract_and_classify", extract_and_classify)
workflow.add_node("evaluate_policy", evaluate_policy)
workflow.add_node("draft_response", draft_response)
workflow.add_node("human_review_interrupt", human_review_interrupt)
workflow.add_node("finalize_action", finalize_action)

workflow.add_edge(START, "extract_and_classify")
workflow.add_edge("extract_and_classify", "evaluate_policy")
workflow.add_edge("evaluate_policy", "draft_response")
workflow.add_edge("draft_response", "human_review_interrupt")
workflow.add_edge("human_review_interrupt", "finalize_action")
workflow.add_edge("finalize_action", END)

_triage_graph = None


def get_triage_graph():
    """Compile and cache the triage StateGraph lazily to avoid import-time MongoDB I/O."""
    global _triage_graph
    if _triage_graph is None:
        client = get_mongo_client()
        checkpointer = MongoDBSaver(
            client=client,
            db_name=settings.CHECKPOINT_DATABASE,  # "opscopilot_ai"
        )
        _triage_graph = workflow.compile(checkpointer=checkpointer)
    return _triage_graph
