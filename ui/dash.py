"""Numbers and screens for Home, Track and Improve. Python does all the sums."""
import calendar
from datetime import date

import pandas as pd
import streamlit as st

import config
from core import db, ledger, review
from core.ledger import rupees
from ui import deals
from ui.common import Book, go


def stats(book: Book) -> dict:
    """This month against the same days of the three months before."""
    day, month = book.today.day, f"{book.today:%Y-%m}"
    e = book.expenses.assign(month=book.expenses.spent_on.str[:7],
                             day=book.expenses.spent_on.str[8:10].astype(int))
    now = e[e.month == month]
    past = [m for m in (ledger.shift(month, -i) for i in (1, 2, 3)) if (e.month == m).any()]
    before = e[e.month.isin(past) & (e.day <= day)]
    usual = before.groupby("category").amount.sum() / max(len(past), 1)
    cats = now.groupby("category").amount.sum().astype(float)
    budgets = (book.profile or {}).get("budgets", {})
    income = float(ledger.month_of(book.entries, month).query("kind == 'income'").amount.sum())
    total = float(now.amount.sum())
    days = calendar.monthrange(book.today.year, book.today.month)[1]
    up = (cats - usual.reindex(cats.index).fillna(0)) if past else cats * 0
    flex = up.drop(["Rent", "EMI", "Health", "Education"], errors="ignore")
    flex = flex[flex > 0].sort_values(ascending=False)
    return {"e": e, "now": now, "month": month, "day": day, "days": days, "past": past,
            "cats": cats, "usual": usual, "up": flex, "budgets": budgets, "income": income,
            "total": total, "limit": sum(budgets.values()),
            "used": float(sum(cats.get(k, 0) for k in budgets))}


def pace_chart(s: dict) -> None:
    def running(month):
        rows = s["e"][(s["e"].month == month) & s["e"].category.isin(s["budgets"])]
        return rows.groupby("day").amount.sum().reindex(range(1, s["days"] + 1), fill_value=0).cumsum()
    data = {"This month": running(s["month"]).where(lambda x: x.index <= s["day"])}
    if s["past"]:
        data["Last month"] = running(s["past"][0])
    data["Budget pace"] = [s["limit"] * d / s["days"] for d in range(1, s["days"] + 1)]
    st.line_chart(pd.DataFrame(data, index=range(1, s["days"] + 1)), x_label="Day of month", y_label="₹")


def ideas(book: Book, s: dict) -> list[tuple[str, str, float]]:
    """What to change, why, and what it could keep in a month."""
    out = []
    for name, more in s["up"].head(3).items():
        share = f", {100 * more / s['total']:.0f}% of this month's spend" if s["total"] else ""
        out.append((f"Bring {name} back to usual",
                    f"{rupees(round(s['cats'][name]))} so far, {rupees(round(more))} above the same days "
                    f"in earlier months. That gap is {rupees(round(more))}{share}.", float(more)))
    for m in deals.waiting(book):
        if m.yearly:
            out.append((m.headline, "A checked deal. Confirm the price before you pay.", m.yearly / 12))
    return sorted(out, key=lambda x: -x[2])


def home(book: Book) -> None:
    s = stats(book)
    if not s["total"]:
        st.subheader("Your dashboard starts with one spend")
        if st.button("Add a spend", type="primary", width="stretch"):
            go("Log")
        return
    st.subheader(f"{book.today:%B} at a glance")
    a, b = st.columns(2)
    a.metric("Spent", rupees(round(s["total"])))
    b.metric("Income left", rupees(round(s["income"] - s["total"])) if s["income"] else "Add income")
    a, b = st.columns(2)
    a.metric("Budget used", f"{100 * s['used'] / s['limit']:.0f}%" if s["limit"] else "Not set")
    b.metric("Not yet spent", f"{100 * (1 - s['total'] / s['income']):.0f}%" if s["income"] else "-")
    if s["limit"]:
        st.markdown("**Spend against budget**")
        pace_chart(s)
        gap = s["limit"] - s["used"]
        st.caption(f"Budgeted categories: {rupees(round(abs(gap)))} {'left' if gap >= 0 else 'over'}, "
                   f"with {s['days'] - s['day']} days to go.")
    elif st.button("Set a budget", width="stretch"):
        go("Plan")
    if found := ideas(book, s):
        title, why, value = found[0]
        with st.container(border=True):
            st.markdown(f"**Next best move: {title}**")
            st.write(why)
            if st.button(f"See how to keep about {rupees(round(value))}", type="primary", width="stretch"):
                go("Review")
    st.markdown("**Where it went**")
    for name, value in s["cats"].nlargest(3).items():
        st.progress(min(value / s["total"], 1.0), text=f"{config.ICONS.get(name, '')} {name}: {rupees(round(value))}")
    if st.button("Explore my spending", width="stretch"):
        go("Entries")


def insights(book: Book) -> None:
    s = stats(book)
    if not s["total"]:
        st.info("Add a spend to see your analysis.")
        return
    fixed = float(s["cats"].reindex(["Rent", "EMI", "Utilities"]).fillna(0).sum())
    a, b, c = st.columns(3)
    a.metric("A day", rupees(round(s["total"] / s["day"])))
    b.metric("Bills share", f"{100 * fixed / s['total']:.0f}%")
    c.metric("Food delivery", rupees(round(float(
        review.tag(s["now"]).query("group in @config.DELIVERY").amount.sum()))))
    months = sorted(s["e"].month.unique())[-6:]
    st.markdown("**Money in and out, by month**")
    st.line_chart(pd.DataFrame({
        "In": [ledger.totals(ledger.month_of(book.entries, m))["income"] for m in months],
        "Out": [ledger.totals(ledger.month_of(book.entries, m))["expense"] for m in months]}, index=months))
    if s["past"]:
        st.markdown("**This month against usual**")
        st.bar_chart(pd.DataFrame({"Usual by now": s["usual"], "This month": s["cats"]}).fillna(0),
                     stack=False, horizontal=True)
    st.markdown("**Who spent**")
    for who, value in s["now"].groupby("member").amount.sum().items():
        st.progress(min(value / s["total"], 1.0), text=f"{who}: {rupees(round(float(value)))}")
    st.markdown("**Top places**")
    for shop, value in s["now"][s["now"].merchant != ""].groupby("merchant").amount.sum().nlargest(5).items():
        st.write(f"{shop}: {rupees(round(float(value)))}")


def actions(book: Book) -> None:
    st.subheader("What could be better")
    found = ideas(book, stats(book))
    if not found:
        st.info("Nothing stands out yet. More entries will sharpen this.")
    for title, why, value in found[:4]:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(why)
            st.caption(f"Could keep about {rupees(round(value))} a month. An estimate, not money saved yet.")
