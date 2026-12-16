import re
from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
@dataclass
class Page:
    number: int  # starts at 1, like in a real book
    text: str

class ExtractionError(Exception):
    """The file could not be read, or it contains no text."""

def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)       # many spaces/tabs -> one space
    text = re.sub(r"\n{3,}", "\n\n", text)    # many blank lines -> one
    return text.strip()

def _extract_pdf(path: Path) -> list[Page]:
    try:
        reader = PdfReader(str(path))
        return [
            Page(number, clean_text(page.extract_text() or ""))
            for number, page in enumerate(reader.pages, start=1)
        ]
    except Exception as exc:
        raise ExtractionError(f"Could not read PDF: {exc}") from exc
def _extract_text_file(path: Path) -> list[Page]:
    text = path.read_text(encoding="utf-8", errors="replace")
    return [Page(1, clean_text(text))]
def extract_pages(path: Path) -> list[Page]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pages = _extract_pdf(path)
    elif suffix in {".txt", ".md"}:
        pages = _extract_text_file(path)
    else:
        raise ExtractionError(f"Unsupported file type: {suffix}")
    if not any(page.text for page in pages):
        raise ExtractionError(
            "No text found. Scanned PDFs are images and need OCR, "
            "which this app does not support."
        )
    return pages