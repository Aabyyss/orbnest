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


def _fts_query(terms: set) -> str:
    """Builds a quoted OR query so user punctuation can never break MATCH."""
    quoted = [f'"{t}"' for t in sorted(terms) if t]
    return " OR ".join(quoted)


def _search_chunks_fts(terms: set, doc_id: Optional[int], top_k: int) -> List[Dict[str, Any]]:
    """FTS5 lookup (fast on large documents). Empty list when FTS is absent."""
    expression = _fts_query(terms)
    if not expression:
        return []
    sql = """
        SELECT c.id, c.document_id, c.chunk_index, c.chunk_text, d.filename,
               bm25(document_chunks_fts) AS rank
        FROM document_chunks_fts
        JOIN document_chunks c ON c.id = document_chunks_fts.rowid
        JOIN documents d ON d.id = c.document_id
        WHERE document_chunks_fts MATCH ?
    """
    params: List[Any] = [expression]
    if doc_id:
        sql += " AND c.document_id = ?"
        params.append(doc_id)
    sql += " ORDER BY rank LIMIT ?"
    params.append(max(1, int(top_k)))

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [
        {
            "chunk_id": r["id"],
            "document_id": r["document_id"],
            "filename": r["filename"],
            "chunk_index": r["chunk_index"],
            "chunk_text": r["chunk_text"],
            "relevance_score": round(1.0 / (1.0 + abs(float(r["rank"] or 0))), 4),
        }
        for r in rows
    ]


def search_document_chunks(query: str, doc_id: Optional[int] = None, top_k: int = 3) -> List[Dict[str, Any]]:
    """
    Retrieves the most relevant document chunks for a query.

    Uses the FTS5 index when the database has one, and falls back to keyword
    frequency scoring on builds without FTS5 or before the index is populated.
    """
    cleaned_query = query.strip().lower()
    terms = set(re.findall(r"\w+", cleaned_query))
    if not terms:
        return []

    try:
        hits = _search_chunks_fts(terms, doc_id, top_k)
    except Exception:
        hits = []
    if hits:
        return hits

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


# --------------------------------------------------------------------------- #
# Document Flashcards & Interactive Quiz Generator
# --------------------------------------------------------------------------- #

def generate_flashcards_from_doc(doc_id: int, count: int = 6) -> List[Dict[str, Any]]:
    """
    Extracts high-yield concepts and definitions from a document to generate flashcards.
    """
    doc = get_document_by_id(doc_id)
    if not doc:
        return []

    # Check if flashcards already generated
    existing = get_document_flashcards(doc_id)
    if existing:
        return existing

    text = doc["content_text"]
    sentences = re.split(r"(?<=[.!?])\s+", text)
    flashcards = []
    now_iso = datetime.now().isoformat()

    # Look for definition patterns ("is defined as", "means", "refers to", "is a", "Key concept:")
    patterns = [
        r"([A-Za-z0-9\s\-]{3,35})\s+(?:is defined as|refers to|is characterized by|means)\s+([^.!?]{20,200})",
        r"([A-Za-z0-9\s\-]{3,30})\s+(?:is a|is an|are)\s+([^.!?]{20,200})",
        r"(?:Note|Important|Key|Summary):\s*([^.!?]{20,180})",
    ]

    for p in patterns:
        for match in re.finditer(p, text, re.IGNORECASE):
            if len(flashcards) >= count:
                break
            if len(match.groups()) == 2:
                front = match.group(1).strip().capitalize()
                back = match.group(2).strip().capitalize()
                if len(front) >= 3 and len(back) >= 15:
                    flashcards.append({"front": front, "back": back, "page": 1})
            elif len(match.groups()) == 1:
                front = "Key Takeaway"
                back = match.group(1).strip().capitalize()
                flashcards.append({"front": front, "back": back, "page": 1})

    # If heuristic found fewer than count, create summary card slices
    if len(flashcards) < 3 and len(sentences) >= 2:
        for idx in range(min(count - len(flashcards), len(sentences) // 2)):
            s = sentences[idx * 2].strip()
            if len(s) > 30:
                words = s.split()
                front = " ".join(words[:4]) + "..."
                back = s
                flashcards.append({"front": front, "back": back, "page": 1})

    # Persist flashcards
    with db_session() as conn:
        cursor = conn.cursor()
        for fc in flashcards:
            cursor.execute(
                """
                INSERT INTO document_flashcards (document_id, front, back, page_number, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (doc_id, fc["front"], fc["back"], fc.get("page", 1), now_iso),
            )

    return get_document_flashcards(doc_id)


def get_document_flashcards(doc_id: int) -> List[Dict[str, Any]]:
    """Retrieves all flashcards associated with a document."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, document_id, front, back, page_number, created_at FROM document_flashcards WHERE document_id = ? ORDER BY id ASC",
            (doc_id,),
        )
        return [dict(r) for r in cursor.fetchall()]


def generate_quiz_from_doc(doc_id: int, count: int = 4) -> List[Dict[str, Any]]:
    """
    Generates multiple-choice quiz questions based on the document content.
    """
    doc = get_document_by_id(doc_id)
    if not doc:
        return []

    existing = get_document_quizzes(doc_id)
    if existing:
        return existing

    import json
    text = doc["content_text"]
    now_iso = datetime.now().isoformat()
    quizzes = []

    # Heuristic question synthesis from flashcards or core concepts
    fcs = generate_flashcards_from_doc(doc_id, count=count + 2)
    if fcs:
        for i, fc in enumerate(fcs[:count]):
            correct = fc["back"]
            # Create plausible distractors
            distractors = [
                f"An unrelated principle not detailed in {doc['filename']}.",
                "A temporary state that only applies under edge conditions.",
                "The inverse opposite of the core premise discussed.",
            ]
            options = [correct] + distractors
            # Shuffle options
            import random
            random.seed(i + doc_id)
            indices = list(range(4))
            random.shuffle(indices)
            shuffled_opts = [options[idx] for idx in indices]
            ans_idx = shuffled_opts.index(correct)

            quizzes.append({
                "question": f"What best describes or defines '{fc['front']}' in {doc['filename']}?",
                "options_json": json.dumps(shuffled_opts),
                "answer_index": ans_idx,
                "explanation": f"Based on the document text: {correct[:180]}...",
                "page": fc.get("page_number", 1),
            })

    # Persist quizzes
    with db_session() as conn:
        cursor = conn.cursor()
        for q in quizzes:
            cursor.execute(
                """
                INSERT INTO document_quizzes (document_id, question, options_json, answer_index, explanation, page_number, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (doc_id, q["question"], q["options_json"], q["answer_index"], q["explanation"], q["page"], now_iso),
            )

    return get_document_quizzes(doc_id)


def get_document_quizzes(doc_id: int) -> List[Dict[str, Any]]:
    """Retrieves all quiz questions for a document."""
    import json
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, document_id, question, options_json, answer_index, explanation, page_number FROM document_quizzes WHERE document_id = ? ORDER BY id ASC",
            (doc_id,),
        )
        rows = cursor.fetchall()

    results = []
    for r in rows:
        d = dict(r)
        d["options"] = json.loads(d["options_json"])
        results.append(d)
    return results


def answer_document_query_with_citations(query: str, doc_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Retrieves relevant passages and constructs an answer with explicit [Page X] citations.
    """
    chunks = search_document_chunks(query, doc_id=doc_id, top_k=3)
    if not chunks:
        return {
            "answer": "No relevant sections found in your uploaded documents for this question. Try uploading more study material or rephrasing your search keywords.",
            "citations": [],
        }

    citations = []
    context_blocks = []
    for c in chunks:
        # Approximate page from chunk index (approx 400 words / page)
        page_est = max(1, (c["chunk_index"] * 400) // 500 + 1)
        cite_tag = f"[{c['filename']} · Page {page_est}]"
        citations.append(cite_tag)
        context_blocks.append(f"{cite_tag}:\n\"{c['chunk_text'][:280]}...\"")

    answer_body = f"Based on {len(chunks)} verified passage(s) in your library:\n\n"
    for cb in context_blocks:
        answer_body += f"• {cb}\n\n"

    return {
        "answer": answer_body.strip(),
        "citations": list(dict.fromkeys(citations)),
    }

