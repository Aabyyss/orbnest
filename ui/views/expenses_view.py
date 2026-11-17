"""
Expenses & Financial Intelligence View
Enables income/expense tracking, automatic smart category inference,
breakdown donut charts, and transaction ledger exploration.
"""

from datetime import date
from pathlib import Path
import streamlit as st
from ui.components import render_header, render_metric_card
from services.expense_service import (
    add_transaction,
    get_transactions,
    delete_transaction,
    get_financial_summary,
    get_spending_by_category,
    get_monthly_trends,
    suggest_category_from_description,
)
from services.analytics_service import build_category_donut_chart, build_income_vs_expense_chart
from config.settings import EXPENSE_TYPES, EXPENSE_CATEGORIES

BASE_DIR = Path(__file__).resolve().parent.parent.parent

CATEGORY_ICONS = {
    "Housing": "🏠",
    "Food & Dining": "🍔",
    "Transportation": "🚗",
    "Utilities": "⚡",
    "Healthcare": "🏥",
    "Entertainment": "🎬",
    "Shopping": "🛍️",
    "Work & Education": "💼",
    "Salary": "💵",
    "Investment": "📈",
    "Freelance": "💻",
    "Other": "📦",
}


def render_expenses_view() -> None:
    """Renders the comprehensive financial intelligence view."""
    render_header(
        title="💰 Financial Intelligence & Expense Tracker",
        subtitle="Monitor cash flows, analyze spending categories, and optimize savings rate",
        badge="Finance",
    )

    # 1. Financial KPI Cards for Current Month
    fin = get_financial_summary()
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        render_metric_card("Monthly Income", f"${fin['monthly_income']:,.2f}", color="emerald")
    with c2:
        render_metric_card("Monthly Expenses", f"${fin['monthly_expense']:,.2f}", color="rose")
    with c3:
        net = fin["monthly_net"]
        render_metric_card(
            "Net Savings",
            f"${net:,.2f}",
            subtext=f"All-time Net: ${fin['all_time_net']:,.2f}",
            color="emerald" if net >= 0 else "rose",
        )
    with c4:
        render_metric_card(
            "Savings Rate",
            f"{fin['savings_rate']}%",
            subtext="Target: >= 20%",
            color="sky" if fin["savings_rate"] >= 20 else "amber",
        )

    # 2. Budget Health Progress Bar
    income = fin["monthly_income"]
    expense = fin["monthly_expense"]
    spent_pct = min(round((expense / income * 100) if income > 0 else (100 if expense > 0 else 0)), 100)
    bar_color = "#2e7d5b" if spent_pct < 70 else ("#e67a1e" if spent_pct < 90 else "#c04848")

    st.markdown(
        f"""
        <div style="margin: 16px 0 14px 0;">
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; font-weight: 700; margin-bottom: 6px;">
                <span style="color: #726556;">Monthly Budget Consumption</span>
                <span style="color: {bar_color}; font-weight: 800;">{spent_pct}% of Income Spent</span>
            </div>
            <div style="background: #eae3d7; border-radius: 8px; height: 10px; overflow: hidden;">
                <div style="background: {bar_color}; width: {spent_pct}%; height: 100%; border-radius: 8px; transition: width 0.3s ease;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Add New Transaction Form (with Smart Auto-Categorization)
    with st.expander("➕ Record New Transaction", expanded=False):
        with st.form("add_transaction_form", clear_on_submit=True):
            f_col1, f_col2, f_col3 = st.columns([1, 1, 1])
            with f_col1:
                trans_type = st.selectbox("Type *", EXPENSE_TYPES, index=0)
            with f_col2:
                amount_val = st.number_input("Amount ($) *", min_value=0.01, step=1.0, value=10.0, format="%.2f")
            with f_col3:
                trans_date = st.date_input("Transaction Date *", value=date.today())

            desc_input = st.text_input("Description / Merchant", placeholder="e.g. Whole Foods grocery, Uber ride to office, Paycheck")
            
            suggested_default = suggest_category_from_description(desc_input) if desc_input else "Other"
            cat_index = EXPENSE_CATEGORIES.index(suggested_default) if suggested_default in EXPENSE_CATEGORIES else 0
            
            selected_cat = st.selectbox("Category *", EXPENSE_CATEGORIES, index=cat_index)

            st.caption("💡 *Tip: The category selector automatically adapts as you type recognized merchant/item keywords!*")
            submit_btn = st.form_submit_button("💳 Record Transaction", use_container_width=True)

            if submit_btn:
                try:
                    add_transaction(
                        trans_type=trans_type,
                        category=selected_cat,
                        amount=amount_val,
                        date_str=trans_date.strftime("%Y-%m-%d"),
                        description=desc_input,
                    )
                    st.success(f"Recorded ${amount_val:,.2f} under {selected_cat} successfully!")
                    st.rerun()
                except Exception:
                    st.toast("Could not record transaction. Please check your inputs.", icon="⚠️")

    # 4. Visual Analytics Section
    st.markdown("### 📈 Spending Analytics & Distribution")
    chart_col1, chart_col2 = st.columns([1, 1])

    with chart_col1:
        cat_data = get_spending_by_category()
        donut_fig = build_category_donut_chart(cat_data)
        st.plotly_chart(donut_fig, width="stretch")

    with chart_col2:
        trend_data = get_monthly_trends(num_months=6)
        trend_fig = build_income_vs_expense_chart(trend_data)
        st.plotly_chart(trend_fig, width="stretch")

    # 5. Interactive Transaction Ledger Table
    st.markdown("### 📜 Transaction Ledger")
    
    t_filter1, t_filter2, t_filter3 = st.columns([1, 1, 1.5])
    with t_filter1:
        type_filter = st.selectbox("Filter Type", ["All"] + EXPENSE_TYPES)
    with t_filter2:
        cat_filter = st.selectbox("Filter Category", ["All"] + EXPENSE_CATEGORIES)
    with t_filter3:
        ledger_search = st.text_input("Search Ledger", placeholder="Search description...")

    transactions = get_transactions(
        trans_type=type_filter,
        category=cat_filter,
        search=ledger_search,
        limit=100,
    )

    if not transactions:
        st.info("No transactions found matching your criteria. Add one using the form above.")
        return

    # Render interactive ledger list
    for t in transactions:
        is_income = (t["type"] == "Income")
        color_style = "color: #2e7d5b;" if is_income else "color: #c04848;"
        prefix = "+" if is_income else "-"
        cat_icon = CATEGORY_ICONS.get(t["category"], "📦")

        with st.container():
            st.markdown(
                """
                <div class="cmd-card" style="padding: 12px 18px; margin-bottom: 8px;">
                """,
                unsafe_allow_html=True,
            )
            l_c1, l_c2, l_c3, l_c4, l_c5 = st.columns([0.18, 0.22, 0.36, 0.16, 0.08])
            with l_c1:
                st.markdown(f"**{t['date']}**")
            with l_c2:
                st.markdown(f"<span class='badge badge-low'>{cat_icon} {t['category']}</span>", unsafe_allow_html=True)
            with l_c3:
                st.markdown(f"<span>{t['description'] or '—'}</span>", unsafe_allow_html=True)
            with l_c4:
                st.markdown(f"<span style='font-weight: 800; font-size: 1.05rem; {color_style}'>{prefix}${t['amount']:,.2f}</span>", unsafe_allow_html=True)
            with l_c5:
                if st.button("🗑️", key=f"del_tx_{t['id']}", help="Delete transaction", use_container_width=True):
                    delete_transaction(t["id"])
                    st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
