"""
iPad-Style Notes View
Provides a cozy Apple Notes / iPad aesthetic for capturing thoughts, checklists,
meeting takeaways, and creative sparks with folders, pinning, and rich markdown.
"""

from datetime import datetime
import streamlit as st
from services.notes_service import (
    create_note,
    get_all_notes,
    get_note_by_id,
    update_note,
    delete_note,
    toggle_pin_note,
    get_folders,
)


def render_notes_view() -> None:
    """Renders the iPad-style Notes application."""
    folders = ["All Notes"] + get_folders()

    # Session state for active note
    if "selected_note_id" not in st.session_state:
        st.session_state["selected_note_id"] = None
    if "selected_note_folder" not in st.session_state:
        st.session_state["selected_note_folder"] = "All Notes"

    # iPad Split Layout (Sidebar List: 38%, Editor Pane: 62%)
    list_col, editor_col = st.columns([0.38, 0.62], gap="medium")

    with list_col:
        # Top Controls: ➕ New Note & Search
        top_btn_c1, top_btn_c2 = st.columns([0.6, 0.4])
        with top_btn_c1:
            if st.button("➕ New Note", key="btn_create_new_note", use_container_width=True, type="primary"):
                active_folder = st.session_state["selected_note_folder"]
                folder_to_use = "Notes" if active_folder == "All Notes" else active_folder
                new_id = create_note(
                    title="New Note",
                    content="",
                    folder=folder_to_use,
                )
                st.session_state["selected_note_id"] = new_id
                st.toast("Created a new note!", icon="📝")
                st.rerun()

        with top_btn_c2:
            current_folder = st.selectbox(
                "Folder",
                options=folders,
                index=folders.index(st.session_state["selected_note_folder"]) if st.session_state["selected_note_folder"] in folders else 0,
                label_visibility="collapsed",
                key="sel_notes_folder_filter",
            )
            if current_folder != st.session_state["selected_note_folder"]:
                st.session_state["selected_note_folder"] = current_folder
                st.rerun()

        search_query = st.text_input("🔍 Search notes...", placeholder="Search keywords...", key="notes_search_box")

        # Retrieve notes matching filter
        notes = get_all_notes(
            folder=st.session_state["selected_note_folder"],
            search=search_query,
        )

        if not notes:
            st.markdown(
                """
                <div class="cmd-card" style="text-align: center; padding: 32px 20px; margin-top: 10px;">
                    <div style="font-size: 2.2rem; margin-bottom: 8px;">📝</div>
                    <div style="font-weight: 850; font-size: 1.05rem; color: #2d2418;">No Notes in this Folder</div>
                    <div style="font-size: 0.85rem; color: #726556; margin-top: 4px;">
                        Click <b>➕ New Note</b> above to jot down your first idea!
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            # Auto-select the first note if none selected or selected note was deleted
            if st.session_state["selected_note_id"] not in [n["id"] for n in notes]:
                st.session_state["selected_note_id"] = notes[0]["id"]

            st.markdown(f"<div style='font-size: 0.76rem; font-weight: 850; color: #8063b5; letter-spacing: 0.08em; text-transform: uppercase; margin: 10px 0 6px 4px;'>{len(notes)} Notes</div>", unsafe_allow_html=True)

            # Note Items List
            for n in notes:
                is_active = (n["id"] == st.session_state["selected_note_id"])
                is_pinned = bool(n["is_pinned"])
                pin_mark = "📌 " if is_pinned else ""
                snippet = (n["content"] or "No additional text").split("\n")[0][:45]
                updated_date = n["updated_at"][:10]

                card_border = "2px solid #a482ff" if is_active else "1.5px solid rgba(255, 255, 255, 0.85)"
                card_bg = "rgba(255, 255, 255, 0.95)" if is_active else "rgba(255, 255, 255, 0.65)"

                with st.container():
                    st.markdown(
                        f"""
                        <div class="cmd-card" style="padding: 14px 16px; margin-bottom: 8px; border: {card_border} !important; background: {card_bg} !important; cursor: pointer;">
                            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                                <div style="font-weight: 850; font-size: 0.98rem; color: #2d2418;">
                                    {pin_mark}{n['title']}
                                </div>
                                <span class="badge" style="background: #fdf2f8; color: #c04880; font-size: 0.68rem; padding: 2px 7px;">
                                    {n['folder']}
                                </span>
                            </div>
                            <div style="font-size: 0.82rem; color: #726556; margin: 4px 0 6px 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                                {snippet}
                            </div>
                            <div style="font-size: 0.72rem; color: #a89f91; font-weight: 600;">
                                {updated_date}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Open Note", key=f"sel_note_btn_{n['id']}", use_container_width=True):
                        st.session_state["selected_note_id"] = n["id"]
                        st.rerun()

    with editor_col:
        active_id = st.session_state.get("selected_note_id")
        active_note = get_note_by_id(active_id) if active_id else None

        if not active_note:
            st.markdown(
                """
                <div class="cmd-card" style="text-align: center; padding: 60px 20px; border-radius: 28px;">
                    <div style="font-size: 3rem; margin-bottom: 12px;">🪐</div>
                    <div style="font-size: 1.3rem; font-weight: 850; color: #2d2418;">Select or Create a Note</div>
                    <div style="font-size: 0.92rem; color: #726556; max-width: 380px; margin: 8px auto 0 auto; line-height: 1.5;">
                        Capture ideas, meeting takeaways, quick checklists, or study summaries in your cozy Orbnest notes.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        # iPad Note Canvas Card
        with st.container():
            st.markdown(
                """
                <div class="cmd-card" style="padding: 22px 26px; border-radius: 28px; background: rgba(255, 255, 255, 0.85) !important;">
                """,
                unsafe_allow_html=True,
            )

            # Metadata Bar: Title, Folder, Pin, Delete
            ed_t1, ed_t2, ed_t3 = st.columns([0.62, 0.22, 0.16])
            with ed_t1:
                edit_title = st.text_input(
                    "Note Title",
                    value=active_note["title"],
                    key=f"note_title_input_{active_note['id']}",
                    label_visibility="collapsed",
                    placeholder="Note Title...",
                )
            with ed_t2:
                available_folders = get_folders()
                folder_idx = available_folders.index(active_note["folder"]) if active_note["folder"] in available_folders else 0
                edit_folder = st.selectbox(
                    "Folder",
                    options=available_folders,
                    index=folder_idx,
                    key=f"note_folder_input_{active_note['id']}",
                    label_visibility="collapsed",
                )
            with ed_t3:
                is_pinned = bool(active_note["is_pinned"])
                pin_btn_label = "📌 Unpin" if is_pinned else "📍 Pin"
                if st.button(pin_btn_label, key=f"pin_note_{active_note['id']}", use_container_width=True):
                    toggle_pin_note(active_note["id"])
                    st.rerun()

            # Note Body Editor
            tab_edit, tab_preview = st.tabs(["✍️ Edit Note", "👁️ Markdown Preview"])

            with tab_edit:
                edit_content = st.text_area(
                    "Content",
                    value=active_note["content"],
                    height=380,
                    key=f"note_content_area_{active_note['id']}",
                    label_visibility="collapsed",
                    placeholder="Start typing your note here... Supports markdown, lists, code, and thoughts.",
                )

            with tab_preview:
                if edit_content.strip():
                    st.markdown(edit_content)
                else:
                    st.caption("Nothing to preview yet. Switch to Edit mode and type your note!")

            # Action Footer: Save & Delete
            act_col1, act_col2, act_col3 = st.columns([0.4, 0.35, 0.25])
            with act_col1:
                if st.button("💾 Save Changes", key=f"btn_save_note_{active_note['id']}", use_container_width=True, type="primary"):
                    update_note(
                        note_id=active_note["id"],
                        title=edit_title,
                        content=edit_content,
                        folder=edit_folder,
                    )
                    st.toast("Note saved successfully!", icon="✅")
                    st.rerun()

            with act_col2:
                st.caption(f"Last updated: {active_note['updated_at'][:16].replace('T', ' ')}")

            with act_col3:
                if st.button("🗑️ Delete", key=f"btn_del_note_{active_note['id']}", use_container_width=True):
                    delete_note(active_note["id"])
                    st.session_state["selected_note_id"] = None
                    st.toast("Note deleted", icon="🗑️")
                    st.rerun()

            st.markdown("</div>", unsafe_allow_html=True)
