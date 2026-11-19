"""
Document Intelligence View
Handles PDF/TXT uploads, text extraction via PyMuPDF, document chunk inspection,
Q&A with explicit page citations, one-click summaries, flashcards, and quizzes.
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
    answer_document_query_with_citations,
    generate_flashcards_from_doc,
    get_document_flashcards,
    generate_quiz_from_doc,
    get_document_quizzes,
)
from services.ai_service import send_chat_message

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_documents_view() -> None:
    """Renders the document intelligence interface."""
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
        render_metric_card("Study AI Suite", "Cards & Quizzes", subtext="Page Citations Enabled", color="amber")

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 2. File Upload Box
    with st.expander("📤 Ingest New Document (PDF or TXT)", expanded=not bool(docs)):
        uploaded_file = st.file_uploader(
            "Choose a document to ingest",
            type=["pdf", "txt"],
            help="Upload research papers, textbook chapters, lecture notes, or receipts.",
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
        st.info("No documents uploaded yet. Upload a PDF or TXT file above to unlock document intelligence, flashcards, and quizzes!")
        return

    # 3. Multi-Tab Intelligence Suite
    tab1, tab2, tab3, tab4 = st.tabs([
        "📚 Document Library",
        "🔍 Q&A & Page Citations",
        "🗂️ Study Flashcards",
        "📝 Interactive Quiz Studio",
    ])

    # Tab 1: Library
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

    # Tab 2: Q&A with Citations
    with tab2:
        st.markdown("### 🤖 Ask Questions with Page Citations")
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
            placeholder="e.g. What are the key laws mentioned in chapter 2?, Summarize the conclusions...",
        )

        q_col1, q_col2 = st.columns([1, 1])
        with q_col1:
            ask_btn = st.button("⚡ Query with Page Citations", use_container_width=True)
        with q_col2:
            quick_summary_btn = st.button("📝 Generate Executive Summary", use_container_width=True)

        if ask_btn and user_query.strip():
            with st.spinner("Searching document context and generating answer with page citations..."):
                cit_res = answer_document_query_with_citations(user_query, doc_id=target_doc_id)
                st.markdown("#### 💡 Answer:")
                st.markdown(cit_res["answer"])

                if cit_res.get("citations"):
                    st.markdown("##### 📌 Page Citations:")
                    for c in cit_res["citations"]:
                        st.markdown(f"- **`{c['filename']}`** · **Page {c['page_number']}** (Relevance: {c['score']})")

        elif quick_summary_btn:
            with st.spinner("Analyzing document structure and drafting summary..."):
                prompt = f"Please provide a comprehensive summary and key takeaways of the document: {selected_target}."
                answer = send_chat_message(prompt)
                st.markdown("#### 📑 Document Summary:")
                st.markdown(answer)

    # Tab 3: Study Flashcards
    with tab3:
        st.markdown("### 🗂️ Document Flashcards Generator")
        st.caption("Generate active recall study flashcards directly from your uploaded documents.")
        
        fc_doc_pick = st.selectbox("Select Document for Flashcards", options=list(doc_options.values()), key="sel_fc_doc")
        fc_doc_id = next((did for did, name in doc_options.items() if name == fc_doc_pick), None)
        
        if st.button("✨ Generate / Refresh Flashcards", key="btn_gen_flashcards"):
            if fc_doc_id:
                with st.spinner("Analyzing text and creating flashcards..."):
                    new_cards = generate_flashcards_from_doc(fc_doc_id)
                    st.toast(f"Generated {len(new_cards)} flashcards!", icon="🗂️")
                    st.rerun()

        # Display Flashcards
        cards = get_document_flashcards(fc_doc_id)
        if cards:
            st.markdown(f"**Found {len(cards)} Flashcards for `{fc_doc_pick}`:**")
            for idx, card in enumerate(cards):
                page_info = f" · Page {card['page_number']}" if card.get("page_number") else ""
                with st.container():
                    st.markdown(
                        f"""
                        <div class="cmd-card" style="padding: 16px 20px; margin-bottom: 10px; border-left: 4px solid #8b5cf6;">
                            <div style="font-size: 0.76rem; font-weight: 850; text-transform: uppercase; color: #7c63c9; margin-bottom: 4px;">
                                Card #{idx + 1}{page_info}
                            </div>
                            <div style="font-size: 1.02rem; font-weight: 750; color: #1c1712; margin-bottom: 8px;">
                                ❓ {card['front']}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    with st.expander(f"💡 Reveal Answer #{idx + 1}"):
                        st.markdown(f"**Answer:** {card['back']}")
        else:
            st.info("No flashcards generated for this document yet. Click 'Generate / Refresh Flashcards' above to generate a deck!")

    # Tab 4: Interactive Quiz Studio
    with tab4:
        st.markdown("### 📝 Interactive Quiz Studio")
        st.caption("Test your comprehension with automated multiple-choice quizzes extracted from your notes.")
        
        quiz_doc_pick = st.selectbox("Select Document for Quiz", options=list(doc_options.values()), key="sel_quiz_doc")
        quiz_doc_id = next((did for did, name in doc_options.items() if name == quiz_doc_pick), None)

        if st.button("🎯 Generate / Refresh Quiz Questions", key="btn_gen_quiz"):
            if quiz_doc_id:
                with st.spinner("Synthesizing quiz questions..."):
                    new_q = generate_quiz_from_doc(quiz_doc_id)
                    st.toast(f"Generated {len(new_q)} quiz questions!", icon="📝")
                    st.rerun()

        quizzes = get_document_quizzes(quiz_doc_id)
        if quizzes:
            st.markdown(f"**Available Questions ({len(quizzes)}):**")
            for q_idx, q in enumerate(quizzes):
                q_page = f" · Page {q['page_number']}" if q.get("page_number") else ""
                st.markdown(
                    f"""
                    <div class="cmd-card" style="padding: 14px 18px; margin-top: 12px; margin-bottom: 6px; border-left: 4px solid #e67a1e;">
                        <div style="font-size: 0.76rem; font-weight: 850; text-transform: uppercase; color: #d97706; margin-bottom: 4px;">
                            Question {q_idx + 1}{q_page}
                        </div>
                        <div style="font-size: 1.02rem; font-weight: 750; color: #1c1712;">
                            {q['question']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                user_ans = st.radio(
                    f"Choose your answer for Q{q_idx + 1}:",
                    options=q["options"],
                    key=f"radio_quiz_{q['id']}",
                    label_visibility="collapsed",
                )
                if st.button(f"Check Answer for Q{q_idx + 1}", key=f"btn_chk_quiz_{q['id']}"):
                    ans_idx = q["options"].index(user_ans) if user_ans in q["options"] else -1
                    if ans_idx == q["answer_index"]:
                        st.success(f"🎉 Correct! {q.get('explanation', '')}")
                    else:
                        correct_option = q["options"][q["answer_index"]] if 0 <= q["answer_index"] < len(q["options"]) else "N/A"
                        st.error(f"❌ Not quite. Correct answer: **{correct_option}**.\n\nExplanation: {q.get('explanation', '')}")
        else:
            st.info("No quiz questions created for this document yet. Click 'Generate / Refresh Quiz Questions' above to start!")
