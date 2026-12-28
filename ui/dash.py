"""Numbers and screens for Home, Track and Improve. Python does all the sums."""
import calendar
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import config
from core import db, kpi, ledger, review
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


def week_chart(s: dict) -> None:
    rows = s["now"][s["now"].category.isin(s["budgets"])]
    spent = rows.groupby((rows.day - 1) // 7).amount.sum()
    names = ["1-7", "8-14", "15-21", "22-28", "29+"][: (s["days"] - 1) // 7 + 1]
    st.bar_chart(pd.DataFrame(
        {"Spent": [float(spent.get(i, 0)) for i in range(len(names))],
         "Allowance": [s["limit"] * min(7, s["days"] - 7 * i) / s["days"] for i in range(len(names))]},
        index=names), stack=False)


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
    chosen = (book.profile or {}).get("actions", {})
    hidden = {t for t, a in chosen.items()
              if a["state"] == "ignore" or (a["state"] == "later" and a["until"] > book.today.isoformat())}
    return sorted((x for x in out if x[0] not in hidden), key=lambda x: -x[2])


def home(book: Book) -> None:
    s = stats(book)
    if not s["total"]:
        st.subheader("Your dashboard starts with one spend")
        if st.button("Add a spend", type="primary", width="stretch"):
            go("Log")
        return
    n = kpi.numbers(book)
    pct = lambda v: "-" if v is None else f"{100 * v:.0f}%"
    st.metric("Safe to spend a day until salary", rupees(round(n["per_day"])),
              None if n["left"] >= 0 else f"over by {rupees(round(-n['left']))}", delta_color="inverse")
    a, b = st.columns(2)
    a.metric("Savings rate, 12 months", pct(n["saving"]))
    b.metric("Committed share", pct(n["committed"]))
    a, b = st.columns(2)
    a.metric("Emergency cover", "-" if n["cover"] is None else f"{n['cover']:.1f} months")
    b.metric("Keep aside for big months", f"{rupees(round(n['aside'], -2))}/mo")
    if st.button("Ask Khazanchi: can we buy it?", type="primary", width="stretch"):
        go("Ask")
    st.markdown("**The year: money in and out**")
    st.line_chart(pd.DataFrame({"In": n["in"], "Out": n["out"]}))
    if n["big"]:
        names = ", ".join(calendar.month_name[int(m[5:])] for m in n["big"])
        st.caption(f"Heavy months last year: {names}.")
    if s["limit"]:
        st.markdown("**This month, week by week**")
        week_chart(s)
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
    n = kpi.numbers(book)
    if n["aside"]:
        with st.container(border=True):
            st.markdown(f"**Keep {rupees(round(n['aside'], -2))} aside each month**")
            st.write("It spreads last year's heavy months over twelve: " + ", ".join(
                f"{calendar.month_abbr[int(m[5:])]} +{rupees(round(v))}" for m, v in n["big"].items()))
            st.caption("Check: the amount set aside each month.")
    found = ideas(book, stats(book))
    if not found:
        st.info("Nothing stands out yet. More entries will sharpen this.")
    chosen = (book.profile or {}).get("actions", {})
    for i, (title, why, value) in enumerate(found[:4]):
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(why)
            st.caption(f"Could keep about {rupees(round(value))} a month. An estimate, not money saved yet.")
            if chosen.get(title, {}).get("state") == "follow":
                st.success("You chose to follow this.")
                for n_, step in enumerate(steps(title, value), 1):
                    st.checkbox(step, key=f"step-{i}-{n_}-{title}")
                if st.button("Stop following", key=f"stop-{i}"):
                    mark(book, title, None)
                continue
            for col, (label, state) in zip(st.columns(3), (("Follow", "follow"), ("Not now", "later"),
                                                           ("Ignore", "ignore"))):
                if col.button(label, key=f"{state}-{i}", width="stretch",
                              type="primary" if state == "follow" else "secondary"):
                    mark(book, title, state)
    if any(a["state"] != "follow" for a in chosen.values()) and st.button("Show hidden suggestions"):
        book.save_profile(actions={t: a for t, a in chosen.items() if a["state"] == "follow"})
        st.rerun()


def mark(book: Book, title: str, state: str | None) -> None:
    chosen = dict((book.profile or {}).get("actions", {}))
    if state:
        chosen[title] = {"state": state, "until": (book.today + timedelta(days=7)).isoformat()}
    else:
        chosen.pop(title, None)
    book.save_profile(actions=chosen)
    st.rerun()


def steps(title: str, value: float) -> list[str]:
    if title.startswith("Bring "):
        name = title[6:].removesuffix(" back to usual")
        return [f"Agree a limit for {name} this month, about {rupees(round(value))} less than now.",
                f"Set it as the {name} budget in Plan.",
                "Before the next spend there, check what is left in Track.",
                "Look again next Sunday."]
    return ["Open the deal under See deals and confirm today's price.",
            "Check the date your current plan renews.",
            "Switch at renewal, then stop the old payment."]
