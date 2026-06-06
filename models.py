from typing import List,Dict,Optional
from pydantic import BaseModel

class Document(BaseModel):
    id: Optional[str] = None
    title : str
    content : str
    metadata : Optional[Dict] = None

class QueryRequest(BaseModel):
    question : str
    top_k : int = 3

class QueryResponse(BaseModel):
    answer : str
    sources : List[Document]