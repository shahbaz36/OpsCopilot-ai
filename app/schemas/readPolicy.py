from pydantic import BaseModel, Field
from typing import Optional, List

class ReadRequest(BaseModel): 
    workspace_id: str
    query: str 
    max_retries: Optional[int] = Field(default=2, ge=0, le=5)

class Citation(BaseModel):
    ref_tag: str
    file_name: str
    page_number: int
    chunk_index: int
    snippet: str
    
class ReadResponse(BaseModel):
    status: str = "success"
    answer: str
    citations: List[Citation]
    retrieval_quality: Optional[str] = None
    retry_count: int = 0