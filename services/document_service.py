"""
Document Intelligence Service Module
Provides text extraction from PDFs and TXT files using PyMuPDF,
sliding-window text chunking, and keyword relevance retrieval.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import re
import pymupdf  # Modern PyMuPDF import
from database.connection import db_session
from config.settings import ALLOWED_DOCUMENT_EXTENSIONS


def _clean_text(raw_text: str) -> str:
    """Normalizes whitespace and removes null bytes or junk characters."""
    if not raw_text:
        return ""
    text = raw_text.replace("\x00", "")
    # Collapse multiple consecutive newlines and spaces
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _chunk_text(text: str, chunk_size_words: int = 400, overlap_words: int = 50) -> List[str]:
    """
    Splits text into overlapping chunks based on word boundaries.
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    total_words = len(words)

    while start < total_words:
        end = min(start + chunk_size_words, total_words)
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end >= total_words:
            break
        start += (chunk_size_words - overlap_words)

    return chunks


def extract_text_from_file(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """
    Extracts text and page count from PDF or TXT file bytes.
    """
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {ALLOWED_DOCUMENT_EXTENSIONS}")

    if ext == ".txt":
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1", errors="replace")
        cleaned = _clean_text(text)
        return {"text": cleaned, "page_count": 1}

    elif ext == ".pdf":
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        page_texts = []
        page_count = len(doc)
        for page_idx in range(page_count):
            page = doc[page_idx]
            page_texts.append(page.get_text())
        full_text = "\n\n".join(page_texts)
        cleaned = _clean_text(full_text)
        doc.close()
        return {"text": cleaned, "page_count": page_count}

    raise ValueError(f"Unhandled file extension: {ext}")


def ingest_document(filename: str, file_bytes: bytes) -> int:
    """
    Processes and persists a document and its contextual chunks into SQLite.
    
    Returns:
        The newly created document ID.
    """
    extracted = extract_text_from_file(file_bytes, filename)
    full_text = extracted["text"]
    page_count = extracted["page_count"]
    file_size = len(file_bytes)
    ext = Path(filename).suffix.lower().replace(".", "").upper()
    uploaded_at = datetime.now().isoformat()

    chunks = _chunk_text(full_text)

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO documents (filename, file_type, file_size, content_text, page_count, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (filename, ext, file_size, full_text, page_count, uploaded_at),
        )
        doc_id = int(cursor.lastrowid)

        # Insert chunks
        for idx, chunk_content in enumerate(chunks):
            cursor.execute(
                """
                INSERT INTO document_chunks (document_id, chunk_index, chunk_text, metadata_json)
                VALUES (?, ?, ?, ?)
                """,
                (doc_id, idx, chunk_content, "{}"),
            )

        return doc_id


def get_all_documents() -> List[Dict[str, Any]]:
    """Retrieves all indexed documents with summary metadata."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT d.id, d.filename, d.file_type, d.file_size, d.page_count, d.uploaded_at,
                   COUNT(c.id) as chunk_count,
                   LENGTH(d.content_text) as char_length
            FROM documents d
            LEFT JOIN document_chunks c ON d.id = c.document_id
            GROUP BY d.id
            ORDER BY d.id DESC
            """
        )
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_document_by_id(doc_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves full document record including full text."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def delete_document(doc_id: int) -> bool:
    """Deletes a document and cascades chunk removal."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        return cursor.rowcount > 0


def search_document_chunks(query: str, doc_id: Optional[int] = None, top_k: int = 3) -> List[Dict[str, Any]]:
    """
    Scores and retrieves the top-k most relevant document chunks for a query
    using keyword frequency and term overlap.
    """
    cleaned_query = query.strip().lower()
    terms = set(re.findall(r"\w+", cleaned_query))
    if not terms:
        return []

    sql = """
        SELECT c.id, c.document_id, c.chunk_index, c.chunk_text, d.filename
        FROM document_chunks c
        JOIN documents d ON c.document_id = d.id
    """
    params: List[Any] = []
    if doc_id:
        sql += " WHERE c.document_id = ?"
        params.append(doc_id)

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()

    scored = []
    for r in rows:
        chunk_lower = r["chunk_text"].lower()
        # Compute term match score
        score = sum(chunk_lower.count(term) for term in terms)
        if score > 0:
            scored.append({
                "chunk_id": r["id"],
                "document_id": r["document_id"],
                "filename": r["filename"],
                "chunk_index": r["chunk_index"],
                "chunk_text": r["chunk_text"],
                "relevance_score": score,
            })

    # Sort descending by relevance score
    scored.sort(key=lambda x: x["relevance_score"], reverse=True)
    return scored[:top_k]
