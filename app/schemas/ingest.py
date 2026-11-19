from pydantic import BaseModel
from typing import Optional

class IngestRequest(BaseModel): 
    documentId: str
    workspaceId: str
    fileName: str
    filePath : str

class IngestResponse(BaseModel): 
    status: str
    documentId : str 
    chunksIndexed: int 
    message: Optional[str] = None 