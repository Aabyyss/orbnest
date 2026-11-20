"""
Tasks View
Full-featured, intuitive, and clean task management board.
Optimized for high readability in Light Theme with instant quick-add,
status tabs, clear labels, and action buttons.
"""

from datetime import date, timedelta
from pathlib import Path
import streamlit as st
from ui.components import render_header, render_metric_card, get_priority_badge_html, get_status_badge_html
from services.task_service import (
    archive_completed_tasks,
    count_archived_tasks,
    create_task,
    delete_task,
    get_all_tasks,
    get_task_focus_minutes,
    get_task_metrics,
    mark_task_status,
    restore_task,
)
from config.settings import TASK_PRIORITIES

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_tasks_view() -> None:
    """Renders the simplified, clear, and high-readability task interface."""
    # 1. Top Metrics Summary Row
    metrics = get_task_metrics()
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Active Tasks", str(metrics["active"]), color="sky")
    with c2:
        render_metric_card("Completed", str(metrics["completed"]), color="emerald")
    with c3:
        render_metric_card("Overdue", str(metrics["overdue"]), color="rose" if metrics["overdue"] > 0 else "emerald")
    with c4:
        render_metric_card("Completion Rate", f"{metrics['completion_rate']}%", color="violet")

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # 2. Simple Quick Add Task Bar (Right at the top, easy to use)
    with st.container():
        st.markdown(
            """
            <div class="cmd-card" style="padding: 16px 22px; margin-bottom: 14px; border-left: 5px solid #a482ff;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 1.15rem; font-weight: 850; color: #1c1712;">
                            ➕ Add Task
                        </div>
                        <div style="font-size: 0.88rem; color: #645548; margin-top: 2px;">
                            Quickly capture what needs to get done. Pick priority &amp; due date, then hit <b>Add Task</b>.
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("quick_add_task_form", clear_on_submit=True):
            f1, f2, f3, f4 = st.columns([3.2, 1.2, 1.2, 1.4])
            with f1:
                new_title = st.text_input(
                    "Task Title",
                    placeholder="✨ What needs to be done? (e.g., Finalize presentation, Review budget)",
                    label_visibility="collapsed",
                )
            with f2:
                new_priority = st.selectbox(
                    "Priority",
                    TASK_PRIORITIES,
                    index=1,
                    label_visibility="collapsed",
                    help="Priority level",
                )
            with f3:
                new_due_date = st.date_input(
                    "Due Date",
                    value=date.today() + timedelta(days=1),
                    label_visibility="collapsed",
                    help="Target completion date",
                )
            with f4:
                submit_quick = st.form_submit_button(
                    "➕ Add Task",
                    use_container_width=True,
                    type="primary",
                )

            if submit_quick:
                if not new_title.strip():
                    st.toast("Please type a task title.", icon="⚠️")
                else:
                    try:
                        create_task(
                            title=new_title.strip(),
                            priority=new_priority,
                            due_date=new_due_date.strftime("%Y-%m-%d"),
                            description="",
                        )
                        st.toast(f"Task '{new_title.strip()}' created successfully!", icon="✅")
                        st.rerun()
                    except Exception:
                        st.toast("Could not create task. Please try again.", icon="⚠️")

    # 3. Search & Sort Toolbar
    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
    t_c1, t_c2, t_c3 = st.columns([2.5, 1, 1])
    with t_c1:
        search_query = st.text_input("Search keywords...", placeholder="Search keywords...", label_visibility="collapsed")
    with t_c2:
        status_filter = st.selectbox("Status", ["All", "Pending", "Completed"], index=0)
    with t_c3:
        sort_by = st.selectbox("Sort By", ["due_date ASC", "priority DESC", "created_at DESC"], index=0)

    # Archive controls: retire finished work without deleting it
    a1, a2, a3 = st.columns([1, 1, 2])
    with a1:
        show_archived = st.toggle("Show archived", key="tasks_show_archived")
    with a2:
        if st.button("🗄️ Archive completed", key="tasks_archive_completed", use_container_width=True):
            archived_count = archive_completed_tasks()
            st.toast(f"Archived {archived_count} completed task(s).", icon="🗄️")
            st.rerun()
    with a3:
        st.caption(f"{count_archived_tasks()} archived task(s) are kept but hidden from the board.")

    st.markdown(f"<div style='font-size: 0.85rem; color: #475569; margin: 4px 0 12px 0;'></div>", unsafe_allow_html=True)

    # Focus minutes logged against each task (from the study ledger)
    try:
        focus_by_task = get_task_focus_minutes()
    except Exception:
        focus_by_task = {}

    # 4. Task List
    def render_task_list(status_filter_val: str):
        try:
            tasks = get_all_tasks(
                status=status_filter_val,
                search=search_query,
                sort_by=sort_by,
                include_archived=show_archived,
            )
        except Exception:
            tasks = []

        if not tasks:
            st.markdown(
                """
                <div style="text-align: center; padding: 32px 16px; background: #ffffff; border: 1px dashed #cbd5e1; border-radius: 12px; margin: 12px 0;">
                    <div style="font-size: 2rem; margin-bottom: 6px;">📭</div>
                    <div style="font-size: 1.1rem; font-weight: 700; color: #0f172a;">No tasks found</div>
                    <div style="font-size: 0.88rem; color: #64748b;">Add a new task using the Quick Add form above.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        st.caption(f"Found {len(tasks)} task(s)")

        for task in tasks:
            is_overdue = task["is_overdue"]
            is_completed = (task["status"] == "Completed")

            prio_color = {
                "Urgent": "#c04848",
                "High": "#e67a1e",
                "Medium": "#c89524",
                "Low": "#2b7da8",
            }.get(task["priority"], "#2b7da8")

            border_accent = "#c04848" if is_overdue else (prio_color if not is_completed else "#2e7d5b")

            with st.container():
                st.markdown(
                    f"""
                    <div class="cmd-card" style="border-left: 5px solid {border_accent} !important; padding: 16px 20px; margin-bottom: 10px; background: #ffffff !important;">
                    """,
                    unsafe_allow_html=True,
                )

                col_info, col_due, col_action, col_delete = st.columns([0.48, 0.22, 0.18, 0.12])

                with col_info:
                    p_badge = get_priority_badge_html(task["priority"])
                    s_badge = get_status_badge_html(task["status"])
                    overdue_marker = " <span style='color: #c04848; font-weight: 850; font-size: 0.82rem;'>⚠️ OVERDUE</span>" if is_overdue else ""

                    title_style = "text-decoration: line-through; color: #726556;" if is_completed else "color: #1c1712; font-weight: 850;"

                    st.markdown(
                        f"""
                        <div>
                            <span style='font-size: 1.12rem; line-height: 1.4; {title_style}'>
                                {task['title']}
                            </span>
                            <div style='margin-top: 6px;'>
                                {p_badge} {s_badge}{overdue_marker}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if task["description"]:
                        st.markdown(f"<div style='color: #4a3e33; font-size: 0.88rem; margin-top: 6px;'>{task['description']}</div>", unsafe_allow_html=True)
                    focused = focus_by_task.get(task["id"], 0)
                    if focused:
                        st.markdown(
                            f"<div style='color: #6d54a8; font-size: 0.82rem; font-weight: 750; margin-top: 4px;'>"
                            f"⏱️ {focused} min focused</div>",
                            unsafe_allow_html=True,
                        )

                with col_due:
                    due_color = "#c04848" if is_overdue else "#4a3e33"
                    st.markdown(
                        f"""
                        <div style='font-size: 0.90rem; color: {due_color}; padding-top: 4px; font-weight: 700;'>
                            📅 Due: <b>{task['due_date']}</b>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if task["completed_at"]:
                        st.caption(f"Done: {task['completed_at'][:10]}")

                with col_action:
                    if task.get("archived_at"):
                        if st.button("↩️ Restore", key=f"restore_{task['id']}", use_container_width=True):
                            restore_task(task["id"])
                            st.rerun()
                    elif is_completed:
                        if st.button("↻ Reopen", key=f"reopen_{task['id']}", use_container_width=True):
                            mark_task_status(task["id"], "Pending")
                            st.rerun()
                    else:
                        if st.button("✓ Complete", key=f"complete_{task['id']}", type="primary", use_container_width=True):
                            mark_task_status(task["id"], "Completed")
                            st.rerun()

                with col_delete:
                    if st.button("🗑️", key=f"del_task_{task['id']}", help="Delete this task", use_container_width=True):
                        delete_task(task["id"])
                        st.rerun()

                st.markdown("</div>", unsafe_allow_html=True)

    render_task_list(status_filter)

    # Import tasks from a spreadsheet export
    with st.expander("📥 Import tasks from CSV", expanded=False):
        st.caption("Expected headers: `title`, `priority`, `due_date`, `description`. Only the title is required.")
        import_file = st.file_uploader("Tasks CSV", type=["csv"], key="tasks_import_file")
        if import_file is not None:
            from services.import_service import import_tasks_csv, parse_tasks_csv

            import_text = import_file.getvalue().decode("utf-8-sig", errors="replace")
            preview = parse_tasks_csv(import_text)
            st.caption(f"{len(preview['rows'])} task(s) ready to import.")
            for error in preview["errors"][:5]:
                st.warning(error)
            if preview["rows"]:
                st.dataframe(preview["rows"][:8], use_container_width=True, hide_index=True)
                if st.button("Import these tasks", type="primary", key="tasks_import_apply", use_container_width=True):
                    imported = import_tasks_csv(import_text)
                    st.success(f"Imported {imported['imported']} task(s).")
                    if imported["failed"]:
                        st.warning("Skipped: " + "; ".join(imported["failed"][:3]))
                    st.rerun()
