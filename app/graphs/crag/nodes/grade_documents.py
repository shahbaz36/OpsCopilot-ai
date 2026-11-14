# Grading Node
from app.graphs.crag.schemas.grading import GradeResult
from app.graphs.crag.prompts.grading import (GRADE_DOCUMENTS_SYSTEM_PROMPT,
    GRADE_DOCUMENTS_USER_TEMPLATE)
from google.genai import types
from app.vectorstore.embedding import get_client
from app.graphs.crag.state import CRAGState

# Helper function
def grade_one_chunk(client, query: str , chunk: dict) -> GradeResult: 
    prompt = GRADE_DOCUMENTS_USER_TEMPLATE.format(
        query = query  ,
         file_name=chunk.get("file_name", "Unknown"),
        page_number=chunk.get("page_number", "N/A"),
        chunk_index=chunk.get("chunk_index", 0),
        text=chunk.get("text", "")
    )
    
    response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        system_instruction=GRADE_DOCUMENTS_SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=GradeResult,
        temperature=0.0,
    ))

    return GradeResult.model_validate_json(response.text)


#Node
def grade_documents(state: CRAGState) -> dict: 
    retrieved_docs = state.get("retrieved_documents", [])
    relevant_documents = []
    total_score = 0.0

    client = get_client() 

    for chunk in retrieved_docs: 
        grade = grade_one_chunk(client, state['user_query'], chunk)
        if grade.is_relevant and grade.score >= 0.70:
            relevant_documents.append(chunk)
            total_score += grade.score

    avg_score = (total_score / len(relevant_documents)) if relevant_documents else 0.0

    if len(relevant_documents) >= 2:
        retrieval_quality = "sufficient"
    elif len(relevant_documents) == 1:
        retrieval_quality = "sufficient" if avg_score >= 0.85 else "insufficient"
    else:
        retrieval_quality = "insufficient" if retrieved_docs else "empty"
        
    return {
        "relevant_documents": relevant_documents,
        "retrieval_quality": retrieval_quality
    }
   

