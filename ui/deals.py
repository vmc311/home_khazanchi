"""Checked deals for things that the family already pays for. The family does the last step."""
from datetime import timedelta

import streamlit as st

from core import db, deals, ledger
from ui import draw_deals, parts
from ui.common import Book, go

state = st.session_state
def waiting(book: Book) -> list[deals.Match]:
    """The deals that can help. A deal that does not pay is no reason to call the family."""
    found = deals.find(book.expenses, db.deal_answers(book.path), book.today)
    return [m for m in found if m.verdict != "costs"]


def bills_soon(book: Book) -> str:
    bills = ledger.upcoming(db.recurring(book.path), book.today, days=7, most=None)
    total = sum(b["amount"] for b in bills)
    return f"Bills of {ledger.rupees(total)} come in the next 7 days." if total else ""


def source(book: Book, d: deals.Deal) -> None:
    age = (book.today - d.checked).days
    when = "today" if age <= 0 else "yesterday" if age == 1 else f"{age} days ago"
    kind = "official page" if d.official else "not an official page, so check the price"
    st.caption(f"Checked {when}: [{d.source}]({d.source_url}), {kind}. The app gets no commission.")


def steps(m: deals.Match, bills: str) -> None:
    d = m.deal
    st.html("<small>You do the last step. The app does not pay, join or cancel.</small>"
            + parts.points([f"{i}. {x}" for i, x in enumerate(d.steps, 1)]
                           + (list(d.fine_print) if m.verdict != "info" else [])
                           + ([bills] if bills and d.rule == "yearly" else [])))
    st.link_button(f"Open {d.open_url.split('/')[2].removeprefix('www.')}", d.open_url,
                   width="stretch")


def answers(book: Book, d: deals.Deal, opened: bool) -> None:
    with st.container(horizontal=True, gap="small"):
        if not opened and st.button("Prepare it", key=f"open-{d.key}", width="stretch"):
            state.opened = d.key
            st.rerun()
        if opened and st.button("I did it", key=f"did-{d.key}", width="stretch"):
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


def row(book: Book, m: deals.Match, bills: str) -> None:
    """A yearly deal: one line, and all the rest behind one tap."""
    with st.container(key=f"row-deal-{m.deal.key}"):
        with st.expander(draw_deals.row(m), expanded=state.get("opened") == m.deal.key):
            st.html("".join(draw_deals.line(x) for x in (
                m.facts[-1], m.facts[0], "It is not a saving until you set it aside.")))
            source(book, m.deal)
            steps(m, bills)
            answers(book, m.deal, True)


def card(book: Book, m: deals.Match, bills: str) -> None:
    """A deal that needs a closer look. In the closed part of the page it has no pane."""
    d = m.deal
    opened = m.verdict != "costs" and state.get("opened") == d.key
    with st.container(key=f"{'pane' if m.verdict == 'info' else 'quiet'}-deal-{d.key}"):
        st.html(draw_deals.head(m))
        if d.key == "swiggy-one":
            st.number_input("Price that Swiggy shows you (₹)", 1, 5000, d.price, step=10,
                            key=f"price-{d.key}")
        source(book, d)
        if opened:
            steps(m, bills)
        elif rest := draw_deals.more(m):
            st.html(rest)
        if m.verdict != "costs":
            answers(book, d, opened)


def teaser(book: Book) -> None:
    """The way into Deals from the Talk page. Draws nothing without a real match."""
    found = waiting(book)
    if not found:
        return
    with st.container(key="pane-deal-teaser", gap="small"):
        st.html(draw_deals.teaser(found))
        if st.button("See the deals", key="open-deals", icon=":material/sell:", width="stretch"):
            go("Deals")


def empty() -> None:
    with st.container(key="pane-deal-empty"):
        st.html('<div class="mid">No deal fits your entries yet</div>' + parts.points([
            "1. Log a recharge or a subscription, with the name of the shop.",
            "2. The app compares it with prices that a person checked.",
            "3. If you can pay less, the deal comes here with the sum."]))
        if st.button("Log an expense", key="deal-log", type="primary", width="stretch"):
            go("Log")


def screen(book: Book) -> None:
    said = db.deal_answers(book.path)
    for line in deals.paid_twice(book.expenses, said, book.today):
        st.warning(line)
    prices = {"swiggy-one": state.get("price-swiggy-one")}
    found = deals.find(book.expenses, said, book.today, prices)
    asked = state.get("opened")            # the deal that the family opened comes first
    found.sort(key=lambda m: m.deal.key != asked)
    st.subheader("What can we pay less for?")
    if any(m.yearly for m in found):
        with st.container(key="pane-deal-total"):
            st.html(draw_deals.total(found))
    bills = bills_soon(book)
    maybe = [m for m in found if m.verdict in ("depends", "costs")]
    for m in found:
        if m.yearly:
            row(book, m, bills)
        elif m not in maybe:
            card(book, m, bills)
    if maybe:
        # with nothing else on the page, a closed line would hide the only answer
        alone = len(maybe) == len(found) or asked in [m.deal.key for m in maybe]
        with st.expander(f"May not pay for you ({len(maybe)})", expanded=alone):
            for m in maybe:
                card(book, m, bills)
    done = {d.key: d for d in deals.DEALS if d.key in deals.hidden(said, book.today)}
    if not found and not done:
        empty()
    elif not found:
        st.info("No deal fits your entries now. That is fine. The app looks at each new entry.")
    if old := deals.stale(book.today):
        st.caption(f"{old} {'deal waits' if old == 1 else 'deals wait'} for a new price check, "
                   "so the app does not show them.")
    if done:
        with st.expander("Your answers"):
            for key, d in done.items():
                a = said[key]
                until = db.date.fromisoformat(a["day"]) + timedelta(days=deals.QUIET_DAYS)
                st.write(f"**{d.name}**: " + ("you did it." if a["answer"] == "taken" else
                                              f"hidden until {until:%d %b}."))
                if st.button("Show it again", key=f"again-{key}"):
                    db.forget_deal(key, book.path)
                    st.rerun()
