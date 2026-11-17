"""
Document Intelligence View
Handles PDF/TXT uploads, text extraction via PyMuPDF, document chunk inspection,
and interactive question answering / summarization.
"""

from pathlib import Path
import streamlit as st
from ui.components import render_header, render_metric_card
from services.document_service import (
    ingest_document,
    get_all_documents,
    get_document_by_id,
    delete_document,
    search_document_chunks,
)
from services.ai_service import send_chat_message

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_documents_view() -> None:
    """Renders the document intelligence interface."""
    render_header(
        title="📄 Document Intelligence & Knowledge Base",
        subtitle="Ingest PDF & TXT documents, extract intelligence, and perform semantic Q&A",
        badge="RAG Engine",
    )

    docs = get_all_documents()
    total_docs = len(docs)
    total_pages = sum(d["page_count"] for d in docs)
    total_chunks = sum(d["chunk_count"] for d in docs)

    # 1. Summary Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Indexed Documents", str(total_docs), color="sky")
    with c2:
        render_metric_card("Total Pages", str(total_pages), color="emerald")
    with c3:
        render_metric_card("Semantic Chunks", str(total_chunks), color="violet")
    with c4:
        render_metric_card("Extraction Pipeline", "PyMuPDF 2.0", subtext="Sliding-Window RAG", color="amber")

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 2. File Upload Box
    with st.expander("📤 Ingest New Document (PDF or TXT)", expanded=not bool(docs)):
        uploaded_file = st.file_uploader(
            "Choose a document to ingest",
            type=["pdf", "txt"],
            help="Upload research papers, receipts, contracts, notes, or manuals.",
        )
        if uploaded_file is not None:
            if st.button("🚀 Process & Ingest Document", use_container_width=True):
                file_bytes = uploaded_file.read()
                filename = uploaded_file.name
                try:
                    with st.spinner("Extracting text and chunking document with PyMuPDF..."):
                        doc_id = ingest_document(filename, file_bytes)
                    st.success(f"Successfully processed and indexed '{filename}' (Document #{doc_id})!")
                    st.rerun()
                except Exception as exc:
                    st.toast(f"Failed to process document: {exc}", icon="⚠️")

    if not docs:
        st.info("No documents uploaded yet. Upload a PDF or TXT file above to unlock document intelligence!")
        return

    # 3. Two-Column Layout: Document Library & Document Q&A
    tab1, tab2 = st.tabs(["📚 Document Library & Reader", "🔍 Document Q&A & Summarizer"])

    with tab1:
        st.markdown("### 📋 Uploaded Documents")
        for d in docs:
            type_badge = "<span class='badge badge-urgent'>PDF</span>" if d["file_type"] == "PDF" else "<span class='badge badge-low'>TXT</span>"
            with st.container():
                st.markdown(
                    """
                    <div class="cmd-card" style="padding: 14px 18px; margin-bottom: 8px;">
                    """,
                    unsafe_allow_html=True,
                )
                d_col1, d_col2, d_col3, d_col4 = st.columns([0.45, 0.25, 0.18, 0.12])
                with d_col1:
                    st.markdown(f"**📄 {d['filename']}** {type_badge}", unsafe_allow_html=True)
                    st.caption(f"Chunks: {d['chunk_count']} &bull; Size: {round(d['file_size']/1024, 1)} KB")
                with d_col2:
                    st.markdown(f"<span style='color: #1c1712; font-weight: 600;'>Pages: <b>{d['page_count']}</b></span><br><span style='font-size: 0.8rem; color: #726556; font-weight: 500;'>Uploaded: {d['uploaded_at'][:10]}</span>", unsafe_allow_html=True)
                with d_col3:
                    if st.button("👁️ View Text", key=f"view_doc_{d['id']}", use_container_width=True):
                        st.session_state["selected_doc_id"] = d["id"]
                with d_col4:
                    if st.button("🗑️", key=f"del_doc_{d['id']}", help="Delete document", use_container_width=True):
                        delete_document(d["id"])
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)

        sel_id = st.session_state.get("selected_doc_id")
        if sel_id:
            full_doc = get_document_by_id(sel_id)
            if full_doc:
                st.markdown(f"#### 📖 Extracted Text: *{full_doc['filename']}*")
                st.text_area("Full Document Text", full_doc["content_text"], height=300, disabled=True)

    with tab2:
        st.markdown("### 🤖 Ask Questions About Your Documents")
        doc_options = {d["id"]: d["filename"] for d in docs}
        selected_target = st.selectbox(
            "Select Document Scope",
            options=["All Documents"] + list(doc_options.values()),
        )
        
        target_doc_id = None
        if selected_target != "All Documents":
            for did, dname in doc_options.items():
                if dname == selected_target:
                    target_doc_id = did
                    break

        user_query = st.text_input(
            "What would you like to know or extract?",
            placeholder="e.g. Summarize the main points, What are the key dates mentioned?...",
        )

        q_col1, q_col2 = st.columns([1, 1])
        with q_col1:
            ask_btn = st.button("⚡ Query Document Intelligence", use_container_width=True)
        with q_col2:
            quick_summary_btn = st.button("📝 Generate Executive Summary", use_container_width=True)

        if ask_btn and user_query.strip():
            with st.spinner("Searching document context and generating answer..."):
                answer = send_chat_message(f"Regarding document {selected_target}: {user_query}")
                st.markdown("#### 💡 Answer:")
                st.markdown(answer)

                chunks = search_document_chunks(user_query, doc_id=target_doc_id, top_k=2)
                if chunks:
                    with st.expander("🔍 View Retrieved Context Chunks"):
                        for c in chunks:
                            st.caption(f"**Chunk #{c['chunk_index']} from `{c['filename']}` (Score: {c['relevance_score']}):**")
                            st.info(c["chunk_text"])

        elif quick_summary_btn:
            with st.spinner("Analyzing document structure and drafting summary..."):
                prompt = f"Please provide a comprehensive summary and key takeaways of the document: {selected_target}."
                answer = send_chat_message(prompt)
                st.markdown("#### 📑 Document Summary:")
                st.markdown(answer)
