"""Save: one goal, what the family owns and owes, and checked deals."""
from datetime import date

import streamlit as st

from core import db, plan
from core.ledger import rupees
from ui import deals, parts, savings
from ui.common import Book, go, plain

state = st.session_state


def screen(book: Book) -> None:
    if part := state.pop("goto_save", None):
        state.save_part = part
    part = st.segmented_control("Part", ["Goal", "Savings", "Deals"], default="Goal",
                                key="save_part", label_visibility="collapsed") or "Goal"
    {"Goal": goal_part, "Savings": savings.screen, "Deals": deals.screen}[part](book)


def goal_part(book: Book) -> None:
    goal = (book.profile or {}).get("goal")
    if not goal:
        st.info("Choose one goal in **More**. You can add a photo.")
        if st.button("Choose a goal", type="primary", width="stretch"):
            go("More")
        return
    if photo := db.load_photo(book.path):
        st.image(photo, width="stretch")
    total = plan.goal_total(goal, book.moves)
    st.subheader(plain(goal["name"]))
    with st.container(key="pane-goal"):
        share = total / goal["target"]
        st.html(f"<small>Set aside</small>{parts.amount(total)}{parts.ticks(share)}"
                + parts.ends(f"{min(share, 1):.0%} of {rupees(goal['target'])}",
                             f"{rupees(plan.goal_per_month(goal))} a month"))
    with st.form("aside", clear_on_submit=True):
        amount = st.number_input("I set aside (₹)", 0, 9_999_999, step=100)
        who = st.selectbox("Who?", book.members)
        if st.form_submit_button("Record it", type="primary") and amount > 0:
            db.add_goal_move(amount, book.today, who, book.path)
            st.rerun()
    st.caption("This app does not move money. Move it in your bank app, then record it here.")
    for m in book.moves[:5]:
        st.text(f"{date.fromisoformat(m['moved_on']):%d %b}  {rupees(m['amount'])}  {m['member']}")
    if book.moves and st.button("Undo the last one"):
        db.undo_goal_move(book.path)
        st.rerun()
