"""One goal, and what the family set aside for it."""
from datetime import date

import streamlit as st

from core import db, plan
from core.ledger import rupees
from ui.common import Book, go


def screen(book: Book) -> None:
    goal = (book.profile or {}).get("goal")
    if not goal:
        st.info("Choose one goal in **More**. You can add a photo.")
        if st.button("Choose a goal", type="primary", width="stretch"):
            go("More")
        return
    if photo := db.load_photo(book.path):
        st.image(photo, width="stretch")
    total = plan.goal_total(goal, book.moves)
    st.subheader(goal["name"])
    with st.container(key="pane-goal"):
        st.html(f'<div class="amount">{rupees(total)}</div>'
                f'<div class="meter"><i style="width:{min(total / goal["target"], 1):.0%}"></i>'
                f"</div><small>set aside of {rupees(goal['target'])}. Your plan is "
                f"{rupees(plan.goal_per_month(goal))} a month.</small>")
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
