"""
Expenses & Financial Intelligence View
Enables income/expense tracking, category budgets, receipt scanning,
breakdown donut charts, trend lines, PKR/USD currency support, and CSV export.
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
    set_category_budget,
    get_budget_status,
    format_currency,
    parse_receipt_text,
    export_expenses_csv,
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
    # Currency Selector Bar
    cur_c1, cur_c2 = st.columns([0.7, 0.3])
    with cur_c2:
        curr_choice = st.radio(
            "Currency",
            options=["PKR (Rs.)", "USD ($)"],
            index=0,
            horizontal=True,
            key="radio_expense_currency",
            label_visibility="collapsed",
        )
    curr_code = "PKR" if "PKR" in curr_choice else "USD"

    # 1. Financial KPI Cards for Current Month
    fin = get_financial_summary()
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        render_metric_card("Monthly Income", format_currency(fin['monthly_income'], curr_code), color="emerald")
    with c2:
        render_metric_card("Monthly Expenses", format_currency(fin['monthly_expense'], curr_code), color="rose")
    with c3:
        net = fin["monthly_net"]
        render_metric_card(
            "Net Savings",
            format_currency(net, curr_code),
            subtext=f"All-time: {format_currency(fin['all_time_net'], curr_code)}",
            color="emerald" if net >= 0 else "rose",
        )
    with c4:
        render_metric_card(
            "Savings Rate",
            f"{fin['savings_rate']}%",
            subtext="Target: >= 20%",
            color="sky" if fin["savings_rate"] >= 20 else "amber",
        )

    # 2. Overall Budget Health Progress Bar
    income = fin["monthly_income"]
    expense = fin["monthly_expense"]
    spent_pct = min(round((expense / income * 100) if income > 0 else (100 if expense > 0 else 0)), 100)
    bar_color = "#2e7d5b" if spent_pct < 70 else ("#e67a1e" if spent_pct < 90 else "#c04848")

    st.markdown(
        f"""
        <div style="margin: 16px 0 14px 0;">
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; font-weight: 700; margin-bottom: 6px;">
                <span style="color: #726556;">Monthly Cash Flow Balance</span>
                <span style="color: {bar_color}; font-weight: 800;">{spent_pct}% of Income Consumed</span>
            </div>
            <div style="background: #eae3d7; border-radius: 8px; height: 10px; overflow: hidden;">
                <div style="background: {bar_color}; width: {spent_pct}%; height: 100%; border-radius: 8px; transition: width 0.3s ease;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Monthly Category Budgets Section
    with st.expander("📊 Monthly Budgets Per Category", expanded=False):
        st.markdown(
            """
            <div style="font-size: 0.85rem; color: #5c4b69; margin-bottom: 12px;">
                Set monthly spending caps for your key categories to maintain financial discipline.
            </div>
            """,
            unsafe_allow_html=True,
        )
        b_status = get_budget_status()
        if b_status:
            for b in b_status:
                b_cat = b["category"]
                b_icon = CATEGORY_ICONS.get(b_cat, "📦")
                b_pct = b["percentage"]
                b_color = "#c04848" if b["is_exceeded"] else ("#e67a1e" if b["is_warning"] else "#2e7d5b")
                st.markdown(
                    f"""
                    <div style="margin-bottom: 10px;">
                        <div style="display: flex; justify-content: space-between; font-size: 0.84rem; font-weight: 750; margin-bottom: 4px;">
                            <span>{b_icon} {b_cat}</span>
                            <span style="color: {b_color};">{format_currency(b['spent'], curr_code)} / {format_currency(b['budget'], curr_code)} ({b_pct}%)</span>
                        </div>
                        <div style="background: #f0eae1; border-radius: 6px; height: 8px; overflow: hidden;">
                            <div style="background: {b_color}; width: {min(b_pct, 100)}%; height: 100%; border-radius: 6px;"></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.caption("No category budgets set yet. Configure one below!")

        # Budget setter form
        with st.form("form_set_budget"):
            sb_c1, sb_c2, sb_c3 = st.columns([0.45, 0.35, 0.2])
            with sb_c1:
                set_b_cat = st.selectbox("Category", [c for c in EXPENSE_CATEGORIES if c not in ["Salary", "Investment", "Freelance"]])
            with sb_c2:
                set_b_lim = st.number_input(f"Monthly Limit ({curr_code})", min_value=100.0, step=500.0, value=15000.0)
            with sb_c3:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                if st.form_submit_button("💾 Save Budget", use_container_width=True):
                    set_category_budget(set_b_cat, set_b_lim)
                    st.toast(f"Budget for {set_b_cat} updated!", icon="🎯")
                    st.rerun()

    # 4. Receipt Photo & Text Scanning Expander
    with st.expander("🧾 Scan Receipt Photo or Text", expanded=False):
        st.markdown(
            """
            <div style="font-size: 0.85rem; color: #5c4b69; margin-bottom: 8px;">
                Upload a photo of your receipt or paste the text content to automatically parse total amount, vendor, date, and suggested category!
            </div>
            """,
            unsafe_allow_html=True,
        )
        receipt_text_input = st.text_area(
            "Paste Receipt Details",
            placeholder="e.g. McDonald's Lahore\nOrder #42\nDate: 2026-11-19\nTotal: Rs. 1850",
            height=90,
            key="input_receipt_raw_text",
        )
        if st.button("🔍 Parse Receipt", key="btn_parse_receipt"):
            if receipt_text_input.strip():
                parsed = parse_receipt_text(receipt_text_input)
                st.session_state["prefill_amount"] = parsed.get("amount") or 0.0
                st.session_state["prefill_desc"] = parsed.get("vendor") or "Receipt expense"
                st.session_state["prefill_cat"] = parsed.get("suggested_category") or "Food & Dining"
                st.session_state["prefill_date"] = parsed.get("date") or date.today().isoformat()
                st.success(f"Receipt parsed! Found Total: Rs. {parsed.get('amount', 0):,.0f} · Vendor: {parsed.get('vendor')} · Category: {parsed.get('suggested_category')}. Pre-filled in form below!")
            else:
                st.warning("Please paste receipt text first.")

    # 5. Add New Transaction Form (with Smart Auto-Categorization)
    with st.expander("➕ Record New Transaction", expanded=False):
        with st.form("add_transaction_form", clear_on_submit=True):
            f_col1, f_col2, f_col3 = st.columns([1, 1, 1])
            with f_col1:
                trans_type = st.selectbox("Type *", EXPENSE_TYPES, index=0)
            with f_col2:
                default_amount = float(st.session_state.pop("prefill_amount", 500.0) or 500.0)
                amount_val = st.number_input(f"Amount ({curr_code}) *", min_value=0.01, step=10.0, value=default_amount, format="%.2f")
            with f_col3:
                trans_date = st.date_input("Transaction Date *", value=date.today())

            default_desc = st.session_state.pop("prefill_desc", "")
            desc_input = st.text_input("Description / Merchant", value=default_desc, placeholder="e.g. Al-Fatah grocery, Shell petrol, Freelance client")
            
            suggested_default = suggest_category_from_description(desc_input) if desc_input else "Other"
            prefill_cat = st.session_state.pop("prefill_cat", suggested_default)
            cat_index = EXPENSE_CATEGORIES.index(prefill_cat) if prefill_cat in EXPENSE_CATEGORIES else 0
            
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
                    st.success(f"Recorded {format_currency(amount_val, curr_code)} under {selected_cat} successfully!")
                    st.rerun()
                except Exception:
                    st.toast("Could not record transaction. Please check your inputs.", icon="⚠️")

    # 5b. Import a spreadsheet export instead of re-typing history
    with st.expander("📥 Import transactions from CSV", expanded=False):
        st.caption(
            "Expected headers: `date`, `type` (Expense/Income), `category`, `amount`, `description`. "
            "Dates may be YYYY-MM-DD or DD/MM/YYYY."
        )
        import_file = st.file_uploader("Transactions CSV", type=["csv"], key="finances_import_file")
        if import_file is not None:
            from services.import_service import import_transactions_csv, parse_transactions_csv

            import_text = import_file.getvalue().decode("utf-8-sig", errors="replace")
            preview = parse_transactions_csv(import_text)
            st.caption(f"{len(preview['rows'])} transaction(s) ready to import.")
            for error in preview["errors"][:5]:
                st.warning(error)
            if preview["rows"]:
                st.dataframe(
                    [
                        {
                            "Date": row["date"],
                            "Type": row["type"],
                            "Category": row["category"],
                            "Amount": row["amount"],
                            "Description": row["description"],
                        }
                        for row in preview["rows"][:8]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
                if st.button(
                    "Import these transactions",
                    type="primary",
                    key="finances_import_apply",
                    use_container_width=True,
                ):
                    imported = import_transactions_csv(import_text)
                    st.success(f"Imported {imported['imported']} transaction(s).")
                    if imported["failed"]:
                        st.warning("Skipped: " + "; ".join(imported["failed"][:3]))
                    st.rerun()

    # 6. Visual Analytics Section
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

    # 7. Interactive Transaction Ledger Table & CSV Export
    st.markdown("### 📜 Transaction Ledger")
    
    t_filter1, t_filter2, t_filter3, t_export = st.columns([0.25, 0.25, 0.32, 0.18])
    with t_filter1:
        type_filter = st.selectbox("Filter Type", ["All"] + EXPENSE_TYPES)
    with t_filter2:
        cat_filter = st.selectbox("Filter Category", ["All"] + EXPENSE_CATEGORIES)
    with t_filter3:
        ledger_search = st.text_input("Search Ledger", placeholder="Search description...")
    with t_export:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        csv_data = export_expenses_csv()
        st.download_button(
            label="📥 Export CSV",
            data=csv_data,
            file_name=f"orbnest_finances_{date.today().isoformat()}.csv",
            mime="text/csv",
            use_container_width=True,
            key="btn_export_finances_csv",
        )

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
                formatted_val = format_currency(t['amount'], curr_code)
                st.markdown(f"<span style='font-weight: 800; font-size: 1.05rem; {color_style}'>{prefix}{formatted_val}</span>", unsafe_allow_html=True)
            with l_c5:
                if st.button("🗑️", key=f"del_tx_{t['id']}", help="Delete transaction", use_container_width=True):
                    delete_transaction(t["id"])
                    st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
