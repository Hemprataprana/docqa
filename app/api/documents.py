from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Chunk, Document
from app.schemas import ChunkOut, DocumentOut, PageOut
from app.services.chunking import chunk_pages
from app.services.extract import ALLOWED_EXTENSIONS, ExtractionError, extract_pages

router = APIRouter(prefix="/documents", tags=["documents"])


def upload_path(doc: Document) -> Path:
    """Where the file lives on disk: data/uploads/<id>.<ext>"""
    return settings.upload_dir / f"{doc.id}{Path(doc.filename).suffix.lower()}"


def get_or_404(db: Session, doc_id: int) -> Document:
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
@router.post("", response_model=DocumentOut, status_code=201)
def upload_document(file: UploadFile, db: Session = Depends(get_db)):
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(415, f"Unsupported file type. Allowed: {allowed}")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if not data:
        raise HTTPException(400, "The file is empty")
    if len(data) > max_bytes:
        raise HTTPException(413, f"File is larger than {settings.max_upload_mb} MB")
    doc = Document(filename=filename)
    db.add(doc)
    db.flush()  # gives doc.id without committing yet
    path = upload_path(doc)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    try:
        pages = extract_pages(path)
    except ExtractionError as exc:
        path.unlink(missing_ok=True)
        db.rollback()  # undo the document row: all or nothing
        raise HTTPException(422, str(exc))
    chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
    doc.num_pages = len(pages)
    doc.num_chunks = len(chunks)
    db.add_all(
        Chunk(document_id=doc.id, page=c.page, chunk_index=c.index, text=c.text)
        for c in chunks
    )
    db.commit()
    db.refresh(doc)
    return doc
@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    query = select(Document).order_by(Document.created_at.desc())
    return db.scalars(query).all()
@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, doc_id)

@router.get("/{doc_id}/pages", response_model=list[PageOut])
def get_document_pages(doc_id: int, db: Session = Depends(get_db)):
    """Debug view: the text we extracted from each page."""
    doc = get_or_404(db, doc_id)
    path = upload_path(doc)
    if not path.exists():
        raise HTTPException(404, "The original file is missing from disk")
    try:
        pages = extract_pages(path)
    except ExtractionError as exc:
        raise HTTPException(422, str(exc))
    return [PageOut(page=p.number, num_chars=len(p.text), text=p.text) for p in pages]
@router.get("/{doc_id}/chunks", response_model=list[ChunkOut])
def get_document_chunks(
    doc_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Debug view: the chunks stored for this document."""
    get_or_404(db, doc_id)
    query = (
        select(Chunk)
        .where(Chunk.document_id == doc_id)
        .order_by(Chunk.chunk_index)
        .offset(skip)
        .limit(limit)
    )
    return [
        ChunkOut(
            id=c.id,
            page=c.page,
            chunk_index=c.chunk_index,
            num_words=len(c.text.split()),
            text=c.text,
        )
        for c in db.scalars(query)
    ]
@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    doc = get_or_404(db, doc_id)
    upload_path(doc).unlink(missing_ok=True)
    db.delete(doc)  # chunks are deleted too (cascade)
    db.commit()