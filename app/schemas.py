from datetime import datetime
from pydantic import BaseModel, ConfigDict

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    num_pages: int
    num_chunks: int
    created_at: datetime

class PageOut(BaseModel):
    page: int
    num_chars: int
    text: str

class ChunkOut(BaseModel):
    id: int
    page: int
    chunk_index: int
    num_words: int
    text: str