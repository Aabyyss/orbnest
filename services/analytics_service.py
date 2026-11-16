"""
Analytics & Interactive Visualization Service
Builds high-performance Plotly charts for productivity, finances, and habits.
Optimized for the aesthetic SaaS Light Theme.
"""

from typing import List, Dict, Any
import plotly.graph_objects as go
import plotly.express as px

# Theme Constants for Aesthetic Light Theme
PLOT_BG_COLOR = "rgba(0,0,0,0)"
PAPER_BG_COLOR = "rgba(0,0,0,0)"
FONT_COLOR = "#334155"  # Slate 700 - high contrast & readable
GRID_COLOR = "rgba(203, 213, 225, 0.4)"  # Slate 300 subtle grid

PALETTE_PRIMARY = "#4f46e5"   # Indigo 600
PALETTE_SUCCESS = "#059669"   # Emerald 600
PALETTE_WARNING = "#d97706"   # Amber 600
PALETTE_DANGER = "#e11d48"    # Rose 600
PALETTE_ACCENT = "#7c3aed"    # Violet 600
PALETTE_SKY = "#0284c7"       # Sky 600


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
        number={"suffix": "%", "font": {"size": 32, "color": "#0f172a"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": FONT_COLOR},
            "bar": {"color": PALETTE_PRIMARY},
            "bgcolor": "rgba(226, 232, 240, 0.5)",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 40], "color": "rgba(225, 29, 72, 0.15)"},
                {"range": [40, 75], "color": "rgba(217, 119, 6, 0.15)"},
                {"range": [75, 100], "color": "rgba(5, 150, 105, 0.15)"},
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
