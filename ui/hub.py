"""Home, Plan, Track and Improve. Python does all the sums."""
from types import SimpleNamespace

import streamlit as st

from core import db, ledger, plan
from core.ledger import rupees
from core import question
from ui import dash, entries, khazanchi
from ui import review as weekly
from ui.common import Book, go



@st.dialog("How to use")
def guide():
    for n, (tab, what) in enumerate([
            ("Home", "See what's safe to spend this month, and steps that can help your goal."), ("Plan", "Add income, set budgets and choose what you're saving for"),
            ("Talk", "“Auto 80, Swiggy 450.” Speak or type, check, and save"),
            ("Track", "Compare your budget with what you actually spent, and catch overspending"),
            ("Improve", "Get periodic reviews, pick changes and find deals on what you already pay for")], 1):
        st.markdown(f"**{n}. {tab}**: {what}")
    if st.button("Got it", type="primary", width="stretch"):
        st.rerun()


def plan_page(book: Book) -> None:
    st.subheader("Set a budget")
    budgets = (book.profile or {}).get("budgets", {})
    with st.expander("Set or change a budget", expanded=not budgets):
        name = st.selectbox("Category", book.categories("expense"), key="plan_for")
        limit = st.number_input("For one month (₹). Zero removes it.", 0, 9_999_999,
                                int(budgets.get(name, 0)), step=500, key=f"plan-{name}")
        if st.button("Save budget", type="primary"):
            rest = {k: v for k, v in budgets.items() if k != name}
            book.save_profile(budgets={**rest, name: limit} if limit else rest)
            st.rerun()
    if budgets:
        spent = ledger.month_of(book.expenses, f"{book.today:%Y-%m}").groupby("category").amount.sum()
        total, used = sum(budgets.values()), float(sum(spent.get(k, 0) for k in budgets))
        st.metric("Current budget", rupees(total))
        st.progress(min(used / total, 1.0), text=f"{rupees(round(used))} spent")
        with st.expander("See the breakdown"):
            for k, v in budgets.items():
                now = float(spent.get(k, 0))
                st.progress(min(now / v, 1.0), text=f"{k}: {rupees(round(now))} of {rupees(v)}")
    income = float(ledger.month_of(book.entries, f"{book.today:%Y-%m}").query("kind == 'income'").amount.sum())
    st.metric("Money in", rupees(income))
    with st.expander("Add income", expanded=not income):
        with st.form("income", clear_on_submit=True):
            amount = st.number_input("Amount (₹)", 0, 9_999_999, step=1000)
            who = st.selectbox("Who?", book.members)
            if st.form_submit_button("Save income", type="primary") and amount:
                db.add([{"kind": "income", "amount": amount, "category": "Salary", "merchant": "Salary",
                         "note": "", "member": who, "account_id": None,
                         "spent_on": book.today.isoformat()}], "text", who, book.path)
                st.rerun()
    bills = [r for r in db.recurring(book.path) if r["active"] and r["entry"]["kind"] == "expense"
             and r["freq"] == "monthly"]
    if bills:
        st.markdown("**Monthly bills**")
        for r in sorted(bills, key=lambda r: r["day"]):
            e = r["entry"]
            st.write(f"Day {r['day']}: {e.get('merchant') or e['category']}, {rupees(e['amount'])}")
    goal = (book.profile or {}).get("goal")
    if goal:
        st.markdown(f"**{goal['name']}**: {rupees(plan.goal_total(goal, book.moves))} of {rupees(goal['target'])}")
    if st.button("Goal and savings", width="stretch"):
        go("Goal")


def track(book: Book) -> None:
    if st.session_state.get("after_save"):
        entries.screen(book)
        return
    view = st.segmented_control("Track view", ["Insights", "Entries"], default="Insights",
                                key="track-view", label_visibility="collapsed") or "Insights"
    if view == "Insights":
        with st.expander("Ask about your spending", expanded=True):
            if q := khazanchi.ask_box(book, "track"):
                found = question.read(q)
                if found["kind"] == "spend":
                    khazanchi.answer(book, found)
                elif st.button("Open this in Ask Khazanchi", type="primary", width="stretch"):
                    st.session_state["khz-text"] = q
                    st.session_state.pop("khz-done", None)
                    go("Ask")
        dash.insights(book)
    else:
        entries.screen(book)


def improve(book: Book) -> None:
    dash.actions(book)
    if st.button("See deals", width="stretch", key="to-deals"):
        go("Deals")
    st.divider()
    weekly.screen(book)


HOME = SimpleNamespace(screen=dash.home)
PLAN = SimpleNamespace(screen=plan_page)
TRACK = SimpleNamespace(screen=track)
IMPROVE = SimpleNamespace(screen=improve)
