"""Ask before you buy: facts and choices. The family decides."""
from datetime import timedelta

import streamlit as st

from core import advisor, db, deals, ledger, sarvam, lang
from ui import parts
from ui.common import Book, go, plain, sarvam_call

state = st.session_state


def bills(book: Book) -> list[dict]:
    return ledger.upcoming(db.recurring(book.path), book.today, days=7, most=None)


def start(book: Book, result, heard: str, who: str) -> None:
    """Keep the question for this visit only. The shared book does not store it."""
    row = {**result.rows[0], "member": who} if result.rows else None
    state.ask = {"intent": result.intent, "item": result.item, "row": row, "heard": heard}
    st.rerun()


def tamil_words(book: Book, found: advisor.Answer) -> str:
    """Sarvam's wording once for each question, checked before the family hears it."""
    key = f"words-{found.item}-{found.amount}-{len(found.facts)}"
    if key not in state:
        draft = sarvam_call(sarvam.word_answer, found.item, found.facts, book=book) or ""
        state[key], why = advisor.safe_script(draft, found.facts)
        if why:
            print("Fixed sentence used:", why)
    return state[key]


def screen(book: Book) -> None:
    from ui.review import voice_button
    ask = state.ask
    st.text(f"You asked: {ask['heard']}")
    if ask["intent"] != "ask":
        text, tamil = advisor.FIXED[ask["intent"]]
        with st.container(key="pane-ask"):
            st.write(text)
            voice_button(f"Hear it in {lang.name()}", tamil, "hear_ask", book)
        close()
        return

    row = ask["row"]
    goal = (book.profile or {}).get("goal")
    found = advisor.answer(ask["item"], row, book.expenses, goal, bills(book), book.today)
    if found.kind == "price":
        st.subheader(ask["item"].capitalize())
        price = st.number_input("How much does it cost? (₹)", 0, 9_999_999, None, step=100,
                                placeholder="Price")
        if st.button("Show me the facts", type="primary", width="stretch") and price:
            row["amount"] = float(price)
            st.rerun()
        close()
        return

    with st.container(key="pane-ask"):
        price = parts.amount(row["amount"]) if row["amount"] else ""
        st.html(f"<small>{parts.escape(ask['item'].capitalize())}</small>{price}"
                + parts.points([f["text"] for f in found.facts]
                               or [advisor.FIXED["need" if found.kind == "need" else "none"][0]]))
        if found.facts:
            if st.button(f"Hear it in {lang.name()}", icon=":material/volume_up:", key="word_ask"):
                script = tamil_words(book, found)
                st.markdown(advisor.fill(script, found.facts, voice=False))
                sound = sarvam_call(sarvam.speak, advisor.fill(script, found.facts, voice=True),
                                    book=book)
                if sound:
                    st.audio(sound, format="audio/mp3", autoplay=True)
        else:
            voice_button(f"Hear it in {lang.name()}",
                         advisor.FIXED["need" if found.kind == "need" else "none"][1],
                         "hear_ask", book)
    if found.kind == "want" and (deal := deals.about(ask["item"], row.get("merchant") or "",
                                                     book.today)):
        with st.container(key="pane-ask-deal"):
            st.html(f"<small>There is a checked deal for this shop</small>"
                    f'<div class="mid">{parts.escape(deal.name)}</div>')
            if st.button("Compare it with my book", width="stretch"):
                state.opened = deal.key
                go("Deals")
    # equal buttons: a dark "Buy it" would push the family to one side
    if st.button("Buy it", width="stretch"):
        buy(book, row)
    if found.kind == "want":
        if st.button("Wait one day", width="stretch"):
            db.add_wish(ask["item"], row, book.today, book.path)
            del state.ask
            state.form = state.get("form", 0) + 1
            state.flash = "On your wish list. I will ask you tomorrow."
            st.rerun()
        st.caption("Wait one day puts this on the wish list in your shared book. "
                   "Your question itself is not saved.")
    close()


def buy(book: Book, row: dict) -> None:
    """Open the check screen with the entry filled in."""
    from ui.log import start_check
    state.pop("ask", None)
    start_check(book, sarvam.ParseResult([{**row, "spent_on": book.today.isoformat()}], "ok"),
                "", "ask", row["member"])


def close() -> None:
    if st.button("Close", width="stretch"):
        del state.ask
        state.form = state.get("form", 0) + 1
        st.rerun()


def wishes(book: Book) -> None:
    """Ask again on the next day."""
    for w in db.open_wishes(book.path):
        ready = book.today >= db.date.fromisoformat(w["asked_on"]) + timedelta(days=1)
        if not ready:
            continue
        with st.container(key=f"pane-wish-{w['id']}"):
            price = ledger.rupees(w["entry"]["amount"])
            st.html(f'<div class="mid">Do you still want this?</div>'
                    f"<small>{parts.escape(w['item'].capitalize())}, {price}</small>")
            if st.button("Yes, I bought it", key=f"yes{w['id']}", width="stretch"):
                db.answer_wish(w["id"], "bought", book.path)
                state.goto = "Log"
                buy(book, w["entry"])
            if st.button("No, let it go", key=f"no{w['id']}", width="stretch"):
                db.answer_wish(w["id"], "dropped", book.path)
                goal = (book.profile or {}).get("goal")
                state.flash = (f"{price} stays with you."
                               + (f" It can go to {plain(goal['name'])}." if goal else ""))
                go("Goal" if goal else "Log")
