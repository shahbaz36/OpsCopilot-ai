from pydantic import BaseModel, Field
from typing import List

class GroundedAnswer(BaseModel):
    """Schema for strictly grounded answer synthesis with citation references."""
    
    has_sufficient_context: bool = Field(
        description="True if the provided documents contained enough facts to answer the question. False if evidence was missing or insufficient."
    )
    
    answer: str = Field(
        description="The detailed response in Markdown format, strictly grounded in the provided documents with inline [Ref-N] citations."
    )
    
    cited_references: List[int] = Field(
        default_factory=list,
        description="List of integer reference numbers cited in the answer (e.g. [1, 2])."
    )