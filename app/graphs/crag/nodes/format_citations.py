import re
from typing import Dict, Any, List
from app.graphs.crag.state import CRAGState


def format_citations(state: CRAGState) -> Dict[str, List[Dict[str, Any]]]:
    """
    Node: Maps inline [Ref-N] tags in generated_answer to relevant_documents metadata.
    Supports variations :[Ref-1], [Ref: 1], [Ref 1], or [ref-1].
    """
    answer = state.get("generated_answer", "")
    relevant_docs = state.get("relevant_documents") or []

    if not answer or not relevant_docs:
        return {"citations": []}

    # Case-insensitive match for [Ref-1], [Ref: 1], [Ref 1], [ref-1]
    cited_nums = [int(n) for n in re.findall(r"\[[Rr]ef[-\s:]*(\d+)\]", answer)]
    unique_refs = sorted(list(set(cited_nums)))

    citations = []
    for ref_num in unique_refs:
        idx = ref_num - 1
        if 0 <= idx < len(relevant_docs):
            doc = relevant_docs[idx]
            text = (doc.get("text") or "").strip()
            snippet = text[:250] + ("..." if len(text) > 250 else "")

            citations.append({
                "ref_tag": f"[Ref-{ref_num}]",
                "file_name": doc.get("file_name", "Unknown"),
                "page_number": doc.get("page_number", 1),
                "chunk_index": doc.get("chunk_index", 0),
                "snippet": snippet,
            })

    return {"citations": citations}
