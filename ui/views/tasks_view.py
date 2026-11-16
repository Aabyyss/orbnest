"""
Tasks View
Full-featured task management board with deadline tracking, priority tagging,
visual progress indicators, and interactive CRUD operations.
"""

from datetime import date, timedelta
from pathlib import Path
import streamlit as st
from ui.components import render_header, render_metric_card, get_priority_badge_html, get_status_badge_html
from services.task_service import (
    create_task,
    get_all_tasks,
    mark_task_status,
    delete_task,
    get_task_metrics,
)
from config.settings import TASK_PRIORITIES, TASK_STATUSES

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_tasks_view() -> None:
    """Renders the comprehensive task management interface."""
    render_header(
        title="📋 Task & Priority Manager",
        subtitle="Organize, schedule, and execute your commitments with deadline intelligence",
        badge="Productivity",
    )

    # 1. Top Statistics Row
    metrics = get_task_metrics()
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_metric_card("Total Tasks", str(metrics["total"]), color="sky")
    with c2:
        render_metric_card("Pending", str(metrics["pending"]), color="amber")
    with c3:
        render_metric_card("In Progress", str(metrics["in_progress"]), color="violet")
    with c4:
        render_metric_card("Completed", str(metrics["completed"]), color="emerald")
    with c5:
        overdue_cnt = metrics["overdue"]
        render_metric_card("Overdue", str(overdue_cnt), color="rose" if overdue_cnt > 0 else "emerald")

    # 2. Visual Progress Bar
    rate = metrics["completion_rate"]
    st.markdown(
        f"""
        <div style="margin: 16px 0 12px 0;">
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; font-weight: 600; margin-bottom: 6px;">
                <span style="color: #94a3b8;">Overall Execution Progress</span>
                <span style="color: #38bdf8;">{rate}% Completed</span>
            </div>
            <div style="background: rgba(255,255,255,0.08); border-radius: 8px; height: 10px; overflow: hidden;">
                <div style="background: linear-gradient(90deg, #38bdf8 0%, #10b981 100%); width: {rate}%; height: 100%; border-radius: 8px; transition: width 0.3s ease;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Add New Task Expander Form
    with st.expander("➕ Create New Task", expanded=False):
        with st.form("create_task_form", clear_on_submit=True):
            f_col1, f_col2, f_col3 = st.columns([2, 1, 1])
            with f_col1:
                new_title = st.text_input("Task Title *", placeholder="e.g. Finalize Q4 strategic review")
            with f_col2:
                new_priority = st.selectbox("Priority *", TASK_PRIORITIES, index=1)
            with f_col3:
                new_due_date = st.date_input("Due Date *", value=date.today() + timedelta(days=1))
            
            new_desc = st.text_area("Description / Notes (Optional)", placeholder="Context, reference links, or checklist items...")
            
            submit_btn = st.form_submit_button("🚀 Add Task", use_container_width=True)
            if submit_btn:
                if not new_title.strip():
                    st.error("Task title cannot be empty.")
                else:
                    try:
                        create_task(
                            title=new_title,
                            priority=new_priority,
                            due_date=new_due_date.strftime("%Y-%m-%d"),
                            description=new_desc,
                        )
                        st.success(f"Task '{new_title}' created successfully!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error creating task: {exc}")

    # 4. Filter & Search Toolbar
    st.markdown("### 🔍 Filter & Search")
    ctrl_c1, ctrl_c2, ctrl_c3, ctrl_c4 = st.columns([1.5, 1, 1, 1])
    with ctrl_c1:
        search_query = st.text_input("Search tasks...", placeholder="Search keywords...", label_visibility="collapsed")
    with ctrl_c2:
        filter_status = st.selectbox("Status", ["All", "Pending", "In Progress", "Completed"], index=0)
    with ctrl_c3:
        filter_priority = st.selectbox("Priority", ["All"] + TASK_PRIORITIES, index=0)
    with ctrl_c4:
        sort_by = st.selectbox("Sort By", ["due_date ASC", "priority DESC", "created_at DESC"], index=0)

    # Fetch tasks matching filters
    tasks = get_all_tasks(
        status=filter_status,
        priority=filter_priority,
        search=search_query,
        sort_by=sort_by,
    )

    st.markdown(f"**Found {len(tasks)} tasks**")
    if not tasks:
        st.info("No tasks found matching your filters. Create a new task above!")
        return

    # 5. Render Individual Task Cards
    for task in tasks:
        is_overdue = task["is_overdue"]
        is_completed = (task["status"] == "Completed")
        
        # Border accent based on priority
        prio_color = {
            "Urgent": "#f43f5e",
            "High": "#fb923c",
            "Medium": "#fbbf24",
            "Low": "#38bdf8",
        }.get(task["priority"], "#38bdf8")
        
        card_border = "#f43f5e" if is_overdue else (prio_color if not is_completed else "#10b981")

        with st.container():
            st.markdown(
                f"""
                <div class="cmd-card" style="border-left: 4px solid {card_border}; padding: 14px 18px; margin-bottom: 10px;">
                """,
                unsafe_allow_html=True,
            )
            t_col1, t_col2, t_col3, t_col4 = st.columns([0.48, 0.22, 0.18, 0.12])

            with t_col1:
                p_badge = get_priority_badge_html(task["priority"])
                s_badge = get_status_badge_html(task["status"])
                overdue_marker = " <span style='color: #f43f5e; font-weight: 700;'>⚠️ OVERDUE</span>" if is_overdue else ""
                strike_open = "<s>" if is_completed else ""
                strike_close = "</s>" if is_completed else ""

                st.markdown(
                    f"""
                    <div>
                        <span style='font-size: 1.05rem; font-weight: 700; color: #f8fafc;'>{strike_open}{task['title']}{strike_close}</span>
                        {p_badge} {s_badge}{overdue_marker}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if task["description"]:
                    st.markdown(f"<div style='color: #94a3b8; font-size: 0.85rem; margin-top: 4px;'>{task['description']}</div>", unsafe_allow_html=True)

            with t_col2:
                due_color = "#f43f5e" if is_overdue else "#94a3b8"
                st.markdown(
                    f"<div style='font-size: 0.85rem; color: {due_color};'>📅 Due: <b>{task['due_date']}</b></div>",
                    unsafe_allow_html=True,
                )
                if task["completed_at"]:
                    st.caption(f"Done: {task['completed_at'][:10]}")

            with t_col3:
                # Fast 1-click status toggle button
                if is_completed:
                    if st.button("↻ Reopen", key=f"reopen_{task['id']}", use_container_width=True):
                        mark_task_status(task["id"], "Pending")
                        st.rerun()
                else:
                    if st.button("✓ Complete", key=f"complete_{task['id']}", use_container_width=True):
                        mark_task_status(task["id"], "Completed")
                        st.rerun()

            with t_col4:
                if st.button("🗑️", key=f"del_task_{task['id']}", help="Delete this task", use_container_width=True):
                    delete_task(task["id"])
                    st.rerun()

            st.markdown("</div>", unsafe_allow_html=True)
