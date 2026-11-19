"""
Analytics & Interactive Visualization Service
Builds high-performance Plotly charts for productivity, finances, and habits.
Optimized for the aesthetic SaaS Light Theme.
"""

from typing import List, Dict, Any
import plotly.graph_objects as go
import plotly.express as px

# Theme Constants for Extej & Abron Studio Warm Cream Palette
PLOT_BG_COLOR = "rgba(0,0,0,0)"
PAPER_BG_COLOR = "rgba(0,0,0,0)"
FONT_COLOR = "#1c1712"  # Ultra-high contrast deep espresso charcoal
GRID_COLOR = "rgba(234, 227, 215, 0.6)"  # Subtle architectural grid

PALETTE_PRIMARY = "#8f6fd6"   # Pastel violet brand
PALETTE_SUCCESS = "#2e7d5b"   # Architectural Sage Emerald
PALETTE_WARNING = "#e67a1e"   # Warm Amber
PALETTE_DANGER = "#c04848"    # Terracotta Crimson
PALETTE_ACCENT = "#7c4d99"    # Warm Plum
PALETTE_SKY = "#2b7da8"       # Deep Steel Teal


def _apply_theme(fig: go.Figure, height: int = 320) -> go.Figure:
    """Applies unified modern SaaS light theme styling to Plotly figures."""
    fig.update_layout(
        paper_bgcolor=PAPER_BG_COLOR,
        plot_bgcolor=PLOT_BG_COLOR,
        font=dict(family="Plus Jakarta Sans, -apple-system, sans-serif", color=FONT_COLOR, size=12),
        margin=dict(l=20, r=20, t=40, b=20),
        height=height,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color=FONT_COLOR),
        ),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID_COLOR, zeroline=False, tickfont=dict(color=FONT_COLOR))
    fig.update_yaxes(showgrid=True, gridcolor=GRID_COLOR, zeroline=False, tickfont=dict(color=FONT_COLOR))
    return fig


def build_income_vs_expense_chart(trends: List[Dict[str, Any]]) -> go.Figure:
    """Creates a grouped bar chart comparing monthly income vs expenses."""
    if not trends:
        fig = go.Figure()
        fig.add_annotation(text="No transaction history available yet.", showarrow=False, font=dict(size=14, color=FONT_COLOR))
        return _apply_theme(fig)

    months = [t["month"] for t in trends]
    incomes = [t["income"] for t in trends]
    expenses = [t["expense"] for t in trends]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=months,
        y=incomes,
        name="Income",
        marker_color=PALETTE_SUCCESS,
        opacity=0.9,
        hovertemplate="Income: $%{y:,.2f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=months,
        y=expenses,
        name="Expense",
        marker_color=PALETTE_DANGER,
        opacity=0.9,
        hovertemplate="Expense: $%{y:,.2f}<extra></extra>",
    ))

    fig.update_layout(barmode="group", title="Monthly Cash Flow (Income vs. Expense)")
    return _apply_theme(fig)


def build_category_donut_chart(category_data: List[Dict[str, Any]]) -> go.Figure:
    """Creates a donut chart representing spending breakdown by category."""
    if not category_data:
        fig = go.Figure()
        fig.add_annotation(text="No expense transactions recorded.", showarrow=False, font=dict(size=14, color=FONT_COLOR))
        return _apply_theme(fig)

    labels = [c["category"] for c in category_data]
    values = [c["amount"] for c in category_data]

    colors = [
        "#0284c7", "#4f46e5", "#ec4899", "#f43f5e", "#059669",
        "#d97706", "#7c3aed", "#0d9488", "#ea580c", "#64748b",
    ]

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.6,
        marker=dict(colors=colors, line=dict(color="#ffffff", width=2)),
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>Amount: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
    )])

    fig.update_layout(
        title="Expense Distribution by Category",
        showlegend=False,
    )
    return _apply_theme(fig)


def build_productivity_gauge(completion_rate: float) -> go.Figure:
    """Builds a circular gauge indicator for task completion rate."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=completion_rate,
        number={"suffix": "%", "font": {"size": 36, "color": "#1c1712", "family": "Plus Jakarta Sans"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": FONT_COLOR},
            "bar": {"color": PALETTE_PRIMARY},
            "bgcolor": "rgba(234, 227, 215, 0.5)",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 40], "color": "rgba(192, 72, 72, 0.18)"},
                {"range": [40, 75], "color": "rgba(230, 122, 30, 0.18)"},
                {"range": [75, 100], "color": "rgba(46, 125, 91, 0.18)"},
            ],
        },
    ))
    fig.update_layout(
        title="Task Completion Rate",
        margin=dict(l=30, r=30, t=50, b=20),
        height=240,
    )
    return _apply_theme(fig, height=240)


def build_priority_distribution_chart(priority_counts: Dict[str, int]) -> go.Figure:
    """Builds a horizontal bar chart displaying task distribution across priorities."""
    priorities = ["Urgent", "High", "Medium", "Low"]
    counts = [priority_counts.get(p, 0) for p in priorities]
    colors = [PALETTE_DANGER, "#ea580c", PALETTE_WARNING, PALETTE_SKY]

    fig = go.Figure(go.Bar(
        x=counts,
        y=priorities,
        orientation="h",
        marker=dict(color=colors),
        hovertemplate="<b>%{y}</b>: %{x} tasks<extra></extra>",
    ))
    fig.update_layout(
        title="Active Tasks by Priority",
        xaxis_title="Number of Tasks",
        height=220,
    )
    return _apply_theme(fig, height=220)


# --------------------------------------------------------------------------- #
# Weekly Productivity Trend & Today's Timeline
# --------------------------------------------------------------------------- #

def build_weekly_trend_chart(days: int = 7) -> go.Figure:
    """
    Builds a stylish multi-metric rolling trend comparing daily focus minutes
    and completed tasks over the last N days.
    """
    from datetime import date, timedelta
    from database.connection import db_session

    today = date.today()
    date_list = [today - timedelta(days=i) for i in reversed(range(days))]
    date_strs = [d.isoformat() for d in date_list]
    day_labels = [d.strftime("%a %d") for d in date_list]

    with db_session() as conn:
        cursor = conn.cursor()
        # Daily focus minutes
        cursor.execute(
            """
            SELECT date, SUM(duration_minutes) as total_min
            FROM study_sessions
            WHERE date >= ? AND date <= ? AND session_type NOT IN ('Short Break', 'Long Break')
            GROUP BY date
            """,
            (date_strs[0], date_strs[-1]),
        )
        study_map = {r["date"]: r["total_min"] for r in cursor.fetchall()}

        # Daily completed tasks
        cursor.execute(
            """
            SELECT substr(completed_at, 1, 10) as c_date, COUNT(*) as cnt
            FROM tasks
            WHERE status = 'Completed' AND completed_at IS NOT NULL
            GROUP BY c_date
            """
        )
        task_map = {r["c_date"]: r["cnt"] for r in cursor.fetchall()}

    focus_vals = [study_map.get(ds, 0) for ds in date_strs]
    task_vals = [task_map.get(ds, 0) for ds in date_strs]

    fig = go.Figure()

    # Focus area trace
    fig.add_trace(go.Scatter(
        x=day_labels,
        y=focus_vals,
        name="Focus Minutes",
        mode="lines+markers",
        line=dict(color="#a482ff", width=3, shape="spline"),
        fill="tozeroy",
        fillcolor="rgba(164, 130, 255, 0.14)",
        hovertemplate="<b>%{x}</b><br>Focus: %{y} min<extra></extra>",
    ))

    # Tasks completed line trace
    fig.add_trace(go.Bar(
        x=day_labels,
        y=task_vals,
        name="Tasks Completed",
        marker_color="rgba(46, 125, 91, 0.65)",
        opacity=0.75,
        hovertemplate="<b>%{x}</b><br>Tasks Done: %{y}<extra></extra>",
        yaxis="y2",
    ))

    fig.update_layout(
        title="7-Day Focus & Velocity Pulse",
        margin=dict(l=20, r=20, t=40, b=20),
        height=260,
        yaxis=dict(title="Focus (min)", showgrid=True, gridcolor=GRID_COLOR),
        yaxis2=dict(
            title="Tasks Done",
            overlaying="y",
            side="right",
            showgrid=False,
            rangemode="tozero",
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return _apply_theme(fig, height=260)


def get_today_timeline() -> List[Dict[str, Any]]:
    """
    Gathers all activities recorded today (study sessions, completed tasks,
    logged expenses, habit check-ins) into a sorted chronological timeline.
    """
    from datetime import date
    from database.connection import db_session

    today_str = date.today().isoformat()
    events = []

    with db_session() as conn:
        cursor = conn.cursor()

        # 1. Study sessions today
        cursor.execute(
            """
            SELECT subject, duration_minutes, session_type, created_at
            FROM study_sessions
            WHERE date = ?
            ORDER BY created_at DESC
            """,
            (today_str,),
        )
        for r in cursor.fetchall():
            time_str = r["created_at"][11:16] if len(r["created_at"]) >= 16 else "Today"
            events.append({
                "time": time_str,
                "icon": "⏱️",
                "title": f"Focus Session: {r['subject']}",
                "detail": f"{r['duration_minutes']} min {r['session_type']}",
                "tag": "Study",
                "color": "#a482ff",
            })

        # 2. Tasks completed today
        cursor.execute(
            """
            SELECT title, priority, completed_at
            FROM tasks
            WHERE status = 'Completed' AND completed_at LIKE ?
            ORDER BY completed_at DESC
            """,
            (f"{today_str}%",),
        )
        for r in cursor.fetchall():
            time_str = r["completed_at"][11:16] if len(r["completed_at"]) >= 16 else "Today"
            events.append({
                "time": time_str,
                "icon": "✅",
                "title": f"Completed: {r['title']}",
                "detail": f"Priority: {r['priority']}",
                "tag": "Task",
                "color": "#2e7d5b",
            })

        # 3. Expenses logged today
        cursor.execute(
            """
            SELECT type, category, amount, description, created_at
            FROM expenses
            WHERE date = ?
            ORDER BY created_at DESC
            """,
            (today_str,),
        )
        for r in cursor.fetchall():
            time_str = r["created_at"][11:16] if len(r["created_at"]) >= 16 else "Today"
            is_inc = (r["type"] == "Income")
            sign = "+" if is_inc else "-"
            events.append({
                "time": time_str,
                "icon": "💵" if is_inc else "💸",
                "title": f"{r['type']}: {r['category']}",
                "detail": f"{sign}Rs. {r['amount']:,.0f} · {r['description'] or 'Logged'}",
                "tag": "Finance",
                "color": "#10b981" if is_inc else "#f43f5e",
            })

        # 4. Habits logged today
        cursor.execute(
            """
            SELECT h.name, l.created_at
            FROM habit_logs l
            JOIN habits h ON l.habit_id = h.id
            WHERE l.date = ? AND l.completed_count > 0
            ORDER BY l.created_at DESC
            """,
            (today_str,),
        )
        for r in cursor.fetchall():
            time_str = r["created_at"][11:16] if len(r["created_at"]) >= 16 else "Today"
            events.append({
                "time": time_str,
                "icon": "🎯",
                "title": f"Habit Checked: {r['name']}",
                "detail": "Streak maintained",
                "tag": "Habit",
                "color": "#f59e0b",
            })

    # Sort reverse chronological
    events.sort(key=lambda x: x["time"], reverse=True)
    return events

