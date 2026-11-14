from langgraph.graph import StateGraph, START, END
from app.graphs.crag.state import CRAGState

# nodes
from app.graphs.crag.nodes.retrieve_documents import retrieve_documents
from app.graphs.crag.nodes.grade_documents import grade_documents
from app.graphs.crag.nodes.rewrite_query import rewrite_query
from app.graphs.crag.nodes.generate_grounded_answer import generate_grounded_answer
from app.graphs.crag.nodes.format_citations import format_citations

# conditional edge router
from app.graphs.crag.edges.routing import route_after_grading


workflow = StateGraph(CRAGState)

workflow.add_node("retrieve_documents", retrieve_documents)
workflow.add_node("grade_documents", grade_documents)
workflow.add_node("rewrite_query", rewrite_query)
workflow.add_node("generate_grounded_answer", generate_grounded_answer)
workflow.add_node("format_citations", format_citations)

workflow.add_edge(START, "retrieve_documents")
workflow.add_edge("retrieve_documents", "grade_documents")
workflow.add_conditional_edges(
    "grade_documents",
    route_after_grading,
    {
        "rewrite_query": "rewrite_query",
        "generate_grounded_answer": "generate_grounded_answer",
    },
)

workflow.add_edge("rewrite_query", "retrieve_documents")
workflow.add_edge("generate_grounded_answer", "format_citations")
workflow.add_edge("format_citations", END)

# Compiled graph
crag_graph = workflow.compile()
