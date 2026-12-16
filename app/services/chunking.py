import re
from dataclasses import dataclass
from app.services.extract import Page
@dataclass
class TextChunk:
    page: int    # page number the chunk came from
    index: int   # position in the whole document, starting at 0
    text: str

def chunk_pages(pages: list[Page], chunk_size: int, overlap: int) -> list[TextChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    step = chunk_size - overlap
    chunks: list[TextChunk] = []
    for page in pages:
        words = list(re.finditer(r"\S+", page.text))  # every word, with its position
        if not words:
            continue
        start = 0
        while start < len(words):
            window = words[start : start + chunk_size]
            text = page.text[window[0].start() : window[-1].end()]
            chunks.append(TextChunk(page.number, len(chunks), text))
            if start + chunk_size >= len(words):
                break  # the window reached the end of the page
            start += step
    return chunks