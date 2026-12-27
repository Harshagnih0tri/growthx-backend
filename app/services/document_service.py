"""Business logic for uploading and processing documents (the ingestion side of RAG)."""

from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException, status
from pypdf import PdfReader
import io
import re

from app.models.user import User
from app.repositories.document_repository import (
    create_document,
    add_chunks,
    get_documents_by_user,
)
from app.services.embedding_service import embed_texts
from app.schemas.document import DocumentRead

CHUNK_SIZE = 500  # most characters in one chunk
HEADING_SIZE = 60  # a short line with no full stop is treated as a heading


def _extract_text(file_bytes: bytes) -> str:
    """Extract all text from a PDF's raw bytes."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages_text)


def _split_sentences(paragraph: str) -> list[str]:
    """Split a paragraph into sentences, cutting only a sentence that is longer than a whole chunk."""
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(paragraph.split()))
    return [s[i : i + CHUNK_SIZE] for s in sentences for i in range(0, len(s), CHUNK_SIZE)]


def _chunk_text(text: str) -> list[str]:
    """Split text into chunks that follow paragraphs and never cut a sentence in half.

    Cutting every 500 characters mixed two topics in one chunk, so its embedding matched
    neither of them well. See evals/README.md for the scores before and after.
    """
    chunks: list[str] = []
    heading = ""
    for paragraph in re.split(r"\n\s*\n", text):
        sentences = _split_sentences(paragraph)
        if not sentences:
            continue

        # Keep a heading with the paragraph below it.
        if len(sentences) == 1 and len(sentences[0]) <= HEADING_SIZE and sentences[0][-1] not in ".!?":
            heading = f"{heading} {sentences[0]}".strip()
            continue

        current, heading = heading, ""
        for sentence in sentences:
            if current and len(current) + 1 + len(sentence) > CHUNK_SIZE:
                chunks.append(current)
                current = ""
            current = f"{current} {sentence}".strip()
        chunks.append(current)

    if heading:
        chunks.append(heading)
    return chunks


def upload_document(db: Session, current_user: User, file: UploadFile) -> DocumentRead:
    """Extract, chunk, embed, and persist an uploaded PDF."""
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported.",
        )

    file_bytes = file.file.read()
    text = _extract_text(file_bytes)

    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No extractable text found in this PDF (it may be a scanned image).",
        )

    chunks = _chunk_text(text)
    embeddings = embed_texts(chunks)

    document = create_document(db, current_user.id, file.filename)
    add_chunks(db, document.id, current_user.id, chunks, embeddings)

    return DocumentRead(
        id=document.id,
        filename=document.filename,
        created_at=document.created_at,
        chunk_count=len(chunks),
    )


def list_documents(db: Session, current_user: User) -> list[DocumentRead]:
    """Return all documents belonging to the current user, with chunk counts."""
    documents = get_documents_by_user(db, current_user.id)
    return [
        DocumentRead(
            id=doc.id,
            filename=doc.filename,
            created_at=doc.created_at,
            chunk_count=len(doc.chunks),
        )
        for doc in documents
    ]