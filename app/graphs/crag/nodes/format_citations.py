from app.graphs.crag.state import CRAGState

# def format_citations(state: CRAGState) -> dict:
#     # Minimal version for now
#     return {"citations": []}

import re
from app.graphs.crag.state import CRAGState

def format_citations(state: CRAGState) -> dict:
    """Node: Maps inline [Ref-N] tags in generated_answer to relevant_documents metadata."""
    answer = state.get("generated_answer", "")
    relevant_docs = state.get("relevant_documents", [])

    if not answer or not relevant_docs:
        return {"citations": []}

    cited_nums = [int(n) for n in re.findall(r"\[Ref-(\d+)\]", answer)]
    unique_refs = sorted(list(set(cited_nums)))

    citations = []
    for ref_num in unique_refs:
        idx = ref_num - 1
        if 0 <= idx < len(relevant_docs):
            doc = relevant_docs[idx]
            citations.append({
                "ref_tag": f"[Ref-{ref_num}]",
                "file_name": doc.get("file_name", "Unknown"),
                "page_number": doc.get("page_number", 1),
                "chunk_index": doc.get("chunk_index", 0),
                "snippet": doc.get("text", "")[:250] + "...",
            })

    return {"citations": citations}