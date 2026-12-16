from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Document
from app.schemas import DocumentOut
router = APIRouter(prefix="/documents", tags=["documents"])

@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    query = select(Document).order_by(Document.created_at.desc())
    return db.scalars(query).all()

@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(doc)
    db.commit()

# TEMPORARY: lets you test the database before real uploads exist.
# We will delete this in Step 3.
@router.post("/fake", response_model=DocumentOut, status_code=201)
def create_fake_document(db: Session = Depends(get_db)):
    doc = Document(filename="test.pdf", num_pages=3, num_chunks=10)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc