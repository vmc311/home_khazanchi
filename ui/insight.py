"""The one card on the Talk page: the most useful true fact in the book, and where to see it."""
from datetime import timedelta

import streamlit as st

from core import db, ledger, review, speech
from core import facts as told
from ui import draw_deals, signals
from ui.common import Book, go
from ui.deals import waiting


def extra(book: Book) -> tuple[str, str, str] | None:
    """The same week and the same sum that the Review page opens with."""
    current, latest = review.monday_of(book.today), review.review_week(book.today)
    week = next((w for w in (latest, current)
                 if review.days_logged(book.expenses, book.quiet, w)), None)
    if week is None:
        return None
    known = db.facts(book.path)
    facts = review.facts(book.expenses, week, book.profile or {}, book.quiet, book.moves,
                         db.load_step(week - timedelta(days=7), book.path), told.kept(known),
                         told.once(known, book.expenses))
    if not (found := facts["leaks"]):
        return None
    when = "last week" if week < current else (
        "this week" if book.today.weekday() == 6 else "this week so far")
    group, amount = found[0]["group"].lower(), ledger.rupees(found[0]["amount"])
    note = f"All of it is {group}." if len(found) == 1 else f"The largest is {group}, {amount}."
    return (signals.signal("extra", "", speech.extra(facts), "more than usual", note,
                           f"Extra {when}"), "See where", "Review")


def deal(book: Book) -> tuple[str, str, str] | None:
    found = waiting(book)
    if not found:
        return None
    if yearly := [m for m in found if m.yearly]:
        html = signals.signal("deal", "Pay", sum(m.yearly for m in yearly), "less a year",
                              f"{draw_deals.count(yearly)} {draw_deals.to_confirm(yearly)}".strip())
    else:
        first = found[0]
        html = signals.signal("deal", first.headline, note=f"{first.deal.name}. " + (
            draw_deals.to_confirm([first]) or first.deal.fine_print[0]))
    return html, "See the deals", "Deals"


def bill(book: Book) -> tuple[str, str, str] | None:
    found = ledger.upcoming(db.recurring(book.path), book.today, days=7, most=None)
    if not found:
        return None
    first, one = found[0], len(found) == 1
    after = f"for {first['name']}" if one else "in bills in the next 7 days"
    note = f"{'Due' if one else first['name'] + ' is first,'} on {first['day']:%d %b}."
    return (signals.signal("bill", "", sum(b["amount"] for b in found), after, note),
            "See coming bills", "Entries")


def card(book: Book) -> None:
    """Draws nothing when the book has too few days, or nothing useful to say."""
    if book.days_to_insights:
        return
    found = extra(book) or deal(book) or bill(book)
    if not found:
        return
    html, label, page = found
    with st.container(key="pane-insight"):
        st.html(html)
        if st.button(label, key="open-insight", width="stretch"):
            go(page)
