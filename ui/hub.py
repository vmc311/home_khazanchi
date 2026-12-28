"""Home, Plan, Track and Improve. Python does all the sums."""
import calendar
from datetime import date, timedelta
from types import SimpleNamespace

import pandas as pd
import streamlit as st

from core import db, ledger, plan, review
from core.ledger import rupees
from ui import deals, entries
from ui import review as weekly
from ui.common import Book, go

BILLS = ("Rent", "EMI", "Utilities")


@st.dialog("How to use")
def guide():
    for n, (tab, what) in enumerate([
            ("Home", "See what's safe to spend this month, and steps that can help your goal."), ("Plan", "Add income, set budgets and choose what you're saving for"),
            ("Talk", ""Auto 80, Swiggy 450." Speak or type, check, and save"),
            ("Track", "Compare your budget with what you actually spent, and catch overspending"),
            ("Improve", "Get periodic reviews, pick changes and find deals on what you already pay for")], 1):
        st.markdown(f"**{n}. {tab}**: {what}")
    if st.button("Got it", type="primary", width="stretch"):
        st.rerun()


def money(book: Book) -> dict:
    month = f"{book.today:%Y-%m}"
    now = ledger.month_of(book.entries, month)
    spent = now[now.kind == "expense"]
    fixed = spent.category.isin(BILLS)
    due = [r for r in db.recurring(book.path) if r["active"] and r["freq"] == "monthly"
           and r["entry"]["kind"] == "expense"
           and book.today.day < r["day"] <= calendar.monthrange(book.today.year, book.today.month)[1]]
    goal = (book.profile or {}).get("goal")
    aside = sum(m["amount"] for m in book.moves if m["moved_on"].startswith(month))
    keep = max(min(plan.goal_per_month(goal), plan.goal_left(goal, book.moves)) - aside, 0) if goal else 0
    m = {"in": float(now[now.kind == "income"].amount.sum()),
         "bills": float(spent[fixed].amount.sum()), "other": float(spent[~fixed].amount.sum()),
         "due": sum(r["entry"]["amount"] for r in due), "goal": keep, "aside": aside}
    m["safe"] = m["in"] - m["bills"] - m["other"] - m["due"] - m["goal"] - aside
    return m


def lower_after_steps(book: Book) -> float:
    """Only finished weeks count: the step's group, the week after it was chosen."""
    tagged, total = review.tag(book.expenses), 0
    last = review.monday_of(book.today)
    for i in range(1, 9):
        week = last - timedelta(weeks=i)
        step = db.load_step(week - timedelta(weeks=1), book.path)
        if step and review.days_logged(book.expenses, book.quiet, week) >= review.FULL_WEEK:
            found = review.in_week(tagged, week)
            total += max(step["before"] - float(found[found.group == step["group"]].amount.sum()), 0)
    return total


def top_step(book: Book):
    if book.days_to_insights:
        return None
    facts = review.facts(book.expenses, review.review_week(book.today), book.profile or {},
                         book.quiet, book.moves)
    return facts["step"]


def home(book: Book) -> None:
    m = money(book)
    st.subheader("What to do now")
    with st.container(border=True):
        if step := top_step(book):
            st.markdown(f"**{step['group']}: order one time less this week, about {rupees(step['value'])}.**")
            goal = (book.profile or {}).get("goal")
            if goal and (need := plan.goal_per_month(goal)):
                a_month = step["value"] * 52 / 12
                st.caption(f"Every week, that is about {rupees(round(a_month))} a month: "
                           f"{round(100 * a_month / need)}% of what {goal['name']} needs.")
            if st.button("Take this step", type="primary", width="stretch"):
                go("Review")
        else:
            st.write("Log a few days, and your first step appears here.")
            if st.button("Add a spend", type="primary", width="stretch"):
                go("Log")
    sure = [d for d in deals.waiting(book) if d.yearly]
    yearly = sum(d.yearly for d in sure)
    if sure and st.button(f"Deals: up to {rupees(yearly)} less in a year", width="stretch"):
        go("Deals")
    a, b = st.columns(2)
    a.metric("Safe to spend this month", rupees(round(m["safe"])) if m["in"] else "Add income")
    b.metric("Lower spend after your steps", rupees(round(lower_after_steps(book))))
    with st.expander("How did we get this?"):
        st.write(f"Money in {rupees(m['in'])}, less bills paid {rupees(m['bills'])}, other spends "
                 f"{rupees(m['other'])}, bills still due {rupees(m['due'])}, goal money recorded "
                 f"{rupees(m['aside'])} and still to keep {rupees(m['goal'])}.")
        st.write("Lower spend: in each full week after a step, how far that group fell below the "
                 "week before the choice, for the last 8 weeks. It is not money in the bank.")
    for label, page in (("Plan: income, budgets, goal", "Plan"), ("Talk: add a spend", "Log"),
                        ("Track: where it went", "Entries"), ("Improve: review and deals", "Review")):
        if st.button(label, key=f"open-{page}", width="stretch"):
            go(page)
    with st.container(border=True):
        st.markdown("**Coming soon: net worth and investments**")
        st.caption("All your money in one place.")


def plan_page(book: Book) -> None:
    m = money(book)
    st.subheader("Plan this month")
    st.metric("Money in", rupees(m["in"]))
    with st.expander("Add income", expanded=not m["in"]):
        with st.form("income", clear_on_submit=True):
            amount = st.number_input("Amount (₹)", 0, 9_999_999, step=1000)
            who = st.selectbox("Who?", book.members)
            if st.form_submit_button("Save income", type="primary") and amount:
                db.add([{"kind": "income", "amount": amount, "category": "Salary", "merchant": "Salary",
                         "note": "", "member": who, "account_id": None,
                         "spent_on": book.today.isoformat()}], "text", who, book.path)
                st.rerun()
    st.markdown("**Budgets**")
    entries.budgets_view(book, f"{book.today:%Y-%m}")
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
    if not st.session_state.get("after_save"):
        m = money(book)
        st.subheader("Cash flow this month")
        for col, (label, key) in zip(st.columns(3), (("In", "in"), ("Bills", "bills"), ("Other", "other"))):
            col.metric(label, rupees(m[key]))
        budgets = (book.profile or {}).get("budgets", {})
        if budgets:
            st.markdown("**Budget and actual**")
            spent = ledger.month_of(book.expenses, f"{book.today:%Y-%m}").groupby("category").amount.sum()
            st.bar_chart(pd.DataFrame(
                {"Budget": list(budgets.values()), "Actual": [float(spent.get(k, 0)) for k in budgets]},
                index=list(budgets)), stack=False, horizontal=True, color=["#C9C9CE", "#3873C8"])
        elif st.button("Set a budget to compare", width="stretch"):
            go("Plan")
    entries.screen(book)


def improve(book: Book) -> None:
    weekly.screen(book)
    if st.button("See deals", width="stretch", key="to-deals"):
        go("Deals")


HOME = SimpleNamespace(screen=home)
PLAN = SimpleNamespace(screen=plan_page)
TRACK = SimpleNamespace(screen=track)
IMPROVE = SimpleNamespace(screen=improve)
