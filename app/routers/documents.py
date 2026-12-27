"""Endpoints for uploading and listing documents used for RAG."""

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.document import DocumentRead, SearchResult
from app.services.document_service import upload_document, list_documents
from app.services.retrieval_service import search_chunks

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentRead, status_code=201)
def upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return upload_document(db, current_user, file)


@router.get("/", response_model=list[DocumentRead])
def get_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_documents(db, current_user)


@router.get("/search", response_model=list[SearchResult])
def search(
    q: str = Query(min_length=1, max_length=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Show the chunks that the assistant would use for this question."""
    return [
        SearchResult(content=chunk.content, score=round(score, 4))
        for chunk, score in search_chunks(db, current_user, q)
    ]
