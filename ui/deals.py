"""Checked deals for things that the family already pays for. The family does the last step."""
from datetime import timedelta

import streamlit as st

from core import db, deals, ledger
from ui import parts
from ui.common import Book

state = st.session_state
LABEL = {"saves": "Saves money", "depends": "It depends on you", "info": "Good to know",
         "costs": "Not for you now"}


def waiting(book: Book) -> list[deals.Match]:
    """The deals that can help. A deal that does not pay is no reason to call the family."""
    found = deals.find(book.expenses, db.deal_answers(book.path), book.today)
    return [m for m in found if m.verdict != "costs"]


def bills_soon(book: Book) -> str:
    bills = ledger.upcoming(db.recurring(book.path), book.today, days=7, most=None)
    total = sum(b["amount"] for b in bills)
    return f"Bills of {ledger.rupees(total)} come in the next 7 days." if total else ""


def card(book: Book, m: deals.Match, bills: str) -> None:
    d = m.deal
    with st.container(key=f"pane-deal-{d.key}"):
        st.html(f"<small>{LABEL[m.verdict]} · {parts.escape(d.name)}</small>"
                f'<div class="mid">{parts.escape(m.headline)}</div>'
                # a warning about medicine is never behind a tap
                + parts.points([*m.facts, *(d.fine_print if m.verdict == "info" else ())]))
        if d.key == "swiggy-one":
            st.number_input("Price that Swiggy shows you (₹)", 1, 5000, d.price, step=10,
                            key=f"price-{d.key}")
        age = (book.today - d.checked).days
        when = "today" if age <= 0 else "yesterday" if age == 1 else f"{age} days ago"
        kind = "official page" if d.official else "not an official page, so check the price"
        st.caption(f"Checked {when}: [{d.source}]({d.source_url}), {kind}.")
        if m.verdict == "costs":
            return
        if state.get("opened") != d.key:
            if st.button("Prepare it", key=f"open-{d.key}", width="stretch"):
                state.opened = d.key
                st.rerun()
        else:
            st.html("<small>You do the last step. The app does not pay, join or cancel.</small>"
                    + parts.points([f"{i}. {x}" for i, x in enumerate(d.steps, 1)]
                                   + (list(d.fine_print) if m.verdict != "info" else [])
                                   + ([bills] if bills and d.rule == "yearly" else [])))
            st.link_button(f"Open {d.open_url.split('/')[2].removeprefix('www.')}", d.open_url,
                           width="stretch")
            if st.button("I did it", key=f"did-{d.key}", width="stretch"):
                db.answer_deal(d.key, "taken", book.today, book.path)
                state.pop("opened", None)
                state.flash = ("I will watch for the old payment." if d.rule == "yearly"
                               else "Noted.")
                st.rerun()
        if st.button("Not for us", key=f"no-{d.key}", width="stretch"):
            db.answer_deal(d.key, "no", book.today, book.path)
            state.pop("opened", None)
            state.flash = "Hidden for 3 months."
            st.rerun()


def screen(book: Book) -> None:
    answers = db.deal_answers(book.path)
    for line in deals.paid_twice(book.expenses, answers, book.today):
        st.warning(line)
    prices = {"swiggy-one": state.get("price-swiggy-one")}
    found = deals.find(book.expenses, answers, book.today, prices)
    asked = state.get("opened")            # the deal that the family opened comes first
    found.sort(key=lambda m: m.deal.key != asked)
    st.subheader("Deals for what you already pay")
    st.caption("The app compares each price with your own entries. It gets no commission.")
    total = sum(m.yearly for m in found)
    if total:
        with st.container(key="pane-deal-total"):
            st.html(f"<small>Less to pay in a year, if you take them</small>{parts.amount(total)}"
                    "<small>This is not a saving until you set it aside.</small>")
    bills = bills_soon(book)
    for m in found:
        card(book, m, bills)
    if not found:
        st.info("No deal fits your entries now. That is fine. The app looks at each new entry.")
    if old := deals.stale(book.today):
        st.caption(f"{old} {'deal waits' if old == 1 else 'deals wait'} for a new price check, "
                   "so the app does not show them.")
    done = {d.key: d for d in deals.DEALS if d.key in deals.hidden(answers, book.today)}
    if done:
        with st.expander("Your answers"):
            for key, d in done.items():
                a = answers[key]
                until = db.date.fromisoformat(a["day"]) + timedelta(days=deals.QUIET_DAYS)
                st.write(f"**{d.name}**: " + ("you did it." if a["answer"] == "taken" else
                                              f"hidden until {until:%d %b}."))
                if st.button("Show it again", key=f"again-{key}"):
                    db.forget_deal(key, book.path)
                    st.rerun()
