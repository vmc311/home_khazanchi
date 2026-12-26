"""Savings: an overview of cards. Each card opens its own page: goal, savings and loans, dates."""
from datetime import date

import streamlit as st

from core import db, ledger, plan
from core import savings as sums
from core.ledger import rupees
from ui import draw_savings, parts, savings, theme
from ui.common import Book, go, place, plain

state = st.session_state


def screen(book: Book) -> None:
    before = state.get("save_part")
    if part := state.pop("goto_save", None):
        state.save_part = part
    elif "save-back" not in state:      # Streamlit forgets this button when another page is drawn,
        state.save_part = None          # so a family that comes back starts on the overview
    part = state.save_part
    with st.container():                # always here, so nothing below it moves and is redrawn
        if part != before:
            theme.scroll_up(part or "Overview")
    with place(("Overview", "Goal", "Savings", "Dates"), part or "Overview", "saving"):
        if part:
            sub_page(book, part)
        else:
            overview(book)


def sub_page(book: Book, part: str) -> None:
    if st.button("Back to overview", key="save-back", icon=":material/arrow_back:"):
        state.save_part = None
        state.pop("save-back", None)
        st.rerun()
    {"Goal": goal_part, "Savings": savings.screen, "Dates": dates_part}[part](book)


def open_part(label: str, part: str) -> None:
    if st.button(label, key=f"open-{part}", width="stretch"):
        state.goto_save = part
        st.rerun()


# ---- the overview ----

def overview(book: Book) -> None:
    holdings = db.holdings(book.path)
    pic = savings.picture_of(book, holdings)
    with st.container(key="pane-save-goal"):
        goal_card(book)
    with st.container(key="pane-save-wealth"):
        st.subheader("What we own and owe")
        if pic.parts or pic.owe[1]:
            label, pair = savings.headline(pic)
            st.html(f'<small>{label}</small><div class="mid">{draw_savings.between(*pair)}</div>'
                    + draw_savings.own_and_owe(pic))
            open_part("Open savings and loans", "Savings")
        else:
            st.write("Add one thing, such as a fixed deposit or a loan. A range is enough.")
            open_part("Add what we own or owe", "Savings")
    with st.container(key="pane-save-dates"):
        dates_card(book, holdings, pic)


def goal_card(book: Book) -> None:
    goal = (book.profile or {}).get("goal")
    if not goal:
        st.subheader("Our goal")
        st.write("Choose one goal, such as a school fund. Then you see here how far you are.")
        if st.button("Choose a goal", width="stretch"):
            go("More")
        return
    total = plan.goal_total(goal, book.moves)
    st.subheader(plain(goal["name"]))
    note = (f"{rupees(plan.goal_per_month(goal))} needed each month"
            if plan.goal_left(goal, book.moves) else "The full amount is set aside.")
    st.html(f'<div class="mid">{rupees(total)} of {rupees(goal["target"])}</div>'
            f"{parts.ticks(total / goal['target'])}<small>{note}</small>")
    with st.expander("Record what you set aside"):
        record(book)
    open_part("Open goal", "Goal")


def dates_card(book: Book, holdings: list[dict], pic: sums.Picture) -> None:
    passed, coming = sums.dates(holdings, book.today)
    months = sums.months_covered(pic, sums.needs_each_month(book.expenses, book.today))
    st.subheader("Dates to watch")
    if coming or passed:
        st.html(draw_savings.next_date((coming or passed[::-1])[0]))
    else:
        st.write("No date to watch yet. Give a deposit, a loan or insurance a date, "
                 "and the next one shows here.")
    if months is not None:
        st.html(("" if coming or passed else draw_savings.months(months))
                + f"<small>{draw_savings.months_text(months)}</small>")
    open_part("Open dates", "Dates")


# ---- the goal ----

def record(book: Book) -> None:
    with st.form("aside", clear_on_submit=True):
        amount = st.number_input("I set aside (₹)", 0, 9_999_999, step=100)
        who = st.selectbox("Who?", book.members)
        if st.form_submit_button("Record it", type="primary") and amount > 0:
            db.add_goal_move(amount, book.today, who, book.path)
            st.rerun()


def goal_part(book: Book) -> None:
    goal = (book.profile or {}).get("goal")
    if not goal:
        st.info("Choose one goal. You can add a photo.")
        if st.button("Choose a goal", type="primary", width="stretch"):
            go("More")
        return
    if photo := db.load_photo(book.path):
        st.image(photo, width="stretch")
    total = plan.goal_total(goal, book.moves)
    st.subheader(plain(goal["name"]))
    with st.container(key="pane-goal"):
        share = total / goal["target"]
        left = plan.goal_left(goal, book.moves)
        st.html(f"<small>Set aside</small>{parts.amount(total)}{parts.ticks(share)}"
                + parts.ends(f"{min(share, 1):.0%} of {rupees(goal['target'])}",
                             f"{rupees(left)} to go" if left else "The full amount")
                + (parts.points([f"{rupees(plan.goal_per_month(goal))} needed each month."])
                   if left else ""))
    record(book)
    st.caption("This app does not move money. Move it in your bank app, then record it here.")
    if not book.moves:
        return
    st.subheader("What you recorded")
    with st.container(key="pane-moves"):
        st.html("".join(
            f'<div class="saverow"><div class="pair"><span>{date.fromisoformat(m["moved_on"]):%d %b}'
            f" · {parts.escape(m['member'])}</span><b>{rupees(m['amount'])}</b></div></div>"
            for m in book.moves[:5]))
        if st.button("Undo the last one", width="stretch"):
            db.undo_goal_move(book.path)
            st.rerun()


# ---- the dates ----

def dates_part(book: Book) -> None:
    holdings = db.holdings(book.path)
    pic = savings.picture_of(book, holdings)
    passed, coming = sums.dates(holdings, book.today)
    st.subheader("Dates to watch")
    if coming:
        with st.container(key="pane-coming"):
            st.html(draw_savings.year_line(coming, book.today) + draw_savings.date_rows(coming))
    if passed:
        with st.container(key="pane-passed"):
            st.html(draw_savings.date_rows(passed))
            st.caption("This date has passed. Change the date, or delete the line if it is closed."
                       if len(passed) == 1 else
                       "These dates have passed. Change them, or delete the lines that are closed.")
    if not coming and not passed:
        st.info("Give a deposit, a loan or insurance a date. Then you see here when it matures, "
                "ends or must be renewed.")
    open_part("Add or change a date", "Savings")
    st.subheader("Months of usual needs covered")
    needs = sums.needs_each_month(book.expenses, book.today)
    months = sums.months_covered(pic, needs)
    if months is None:
        st.info("This needs four weeks of entries first, with food, rent or bills." if not needs else
                "Add your bank account or cash in Entries first.")
        return
    with st.container(key="pane-months"):
        st.html(f'<div class="mid">{"Less than 1 month" if months < 1 else f"About {months:.1f} months"}'
                f"</div>{draw_savings.months(months)}"
                + parts.points([f"Bank and cash: {rupees(round(pic.ready))}",
                                f"Usual needs in a month: about {rupees(round(needs))}"]))
        st.caption("Usual needs are rent, food, EMIs and other needs in your entries, "
                   "from the last 90 days at most.")
