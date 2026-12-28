"""One clarifying question a day, as a card on the Log page."""
import hashlib

import streamlit as st

from core import asker, db, sarvam, lang
from ui import parts
from ui.common import Book, just_spoken, sarvam_call

state = st.session_state


def card(book: Book) -> None:
    """Draws nothing when there is no question for today."""
    asked = db.questions(book.path)
    q = asker.next_question(book.entries, book.expenses, db.facts(book.path), asked,
                            db.recurring(book.path), book.today, book.members)
    if q is None:
        return
    if (q.key, book.today.isoformat()) not in {(x["key"], x["asked_on"]) for x in asked}:
        db.add_question(q.key, book.today, book.path)
    from ui.review import voice_button
    key = f"question-{book.path}-{q.key}-"
    with st.container(key="pane-question"):
        st.html("<small>One question for today</small>"
                f'<div class="mid">{parts.escape(q.text)}</div>')
        value = choices(q, key)
        with st.expander("Say it in your words"):
            value = own_words(book, q, key) or value
        # Skip comes first, so that the sound opens on its own line below
        with st.container(horizontal=True):
            if st.button("Skip", key=f"{key}skip"):
                db.close_question(q.key, "skipped", "", book.path)
                state.flash = "Skipped. I will not ask this again."
                st.rerun()
            voice_button(f"Hear it in {lang.name()}", q.tamil, f"{key}hear", book)
    if value:
        answer(book, q, value)
        st.rerun()


def choices(q: asker.Question, key: str) -> str:
    """Equal buttons, two on a line, so that no answer looks like the right one."""
    value = ""
    for i in range(0, len(q.options), 2):
        with st.container(key=f"line-question-{i}"):
            for (option, label), column in zip(q.options[i:i + 2], st.columns(2)):
                if column.button(label, key=f"{key}{option}", width="stretch"):
                    value = option
    return value


def own_words(book: Book, q: asker.Question, key: str) -> str:
    """Voice or text to one option. The words themselves are not stored."""
    audio = st.audio_input("Tap the coin and speak your answer", sample_rate=16000, key=f"{key}audio")
    typed = st.text_input("Or type it", key=f"{key}typed", max_chars=200)
    st.caption("Sarvam reads your words. The book keeps only the answer.")
    spoken = just_spoken(audio, "question")
    if not (st.button("Use my words", key=f"{key}use", width="stretch") or spoken):
        return ""
    heard = typed.strip()
    if audio and (spoken or not heard):
        data = audio.getvalue()
        name = f"{key}{hashlib.sha256(data).hexdigest()}"          # pay for one recording once
        if name not in state:
            text = sarvam_call(sarvam.transcribe, data, book=book)
            if text is not None:
                state[name] = text.strip()
        heard = state.get(name, "")
        if heard:
            st.text(f"Heard: {heard}")
    if not heard:
        st.warning("I have no words to read. Speak, type, or tap an answer above.")
        return ""
    value = sarvam_call(asker.parse_reply, q, heard, book=book)
    if not value:
        st.warning("I am not sure which answer you mean. Tap one of the answers above.")
    return value or ""


def answer(book: Book, q: asker.Question, value: str) -> None:
    """Save the fact and close the question. The More page uses this too."""
    # the monthly entry comes first: a second tap can stop the script at the next state change
    note = set_monthly(book, q.subject, value == "yes") if q.kind == "repeat" else ""
    db.save_fact(q.kind, q.subject, value, book.today, book.path)
    db.close_question(q.key, "answered", value, book.path)
    state.flash = note or (
        "Thank you. I will remember this. You can change it behind the icon at the top.")


def set_monthly(book: Book, subject: str, on: bool) -> str:
    """Yes makes one monthly entry, or starts a paused one again. No pauses it."""
    mine = [r for r in db.recurring(book.path)
            if asker.fold(r["entry"].get("merchant") or r["entry"].get("note"))
            == asker.fold(subject)]
    start = asker.first_of_next_month(book.today).isoformat()
    if not on:
        for r in mine:
            db.save_recurring({**r, "active": False}, book.path)
        return "Saved. The monthly entry is paused." if mine else ""
    if mine:
        if any(r["active"] for r in mine):
            return ""
        new = {**mine[0], "active": True, "start": start}
    else:
        new = asker.monthly_entry(subject, book.entries, book.today)
        if not new:
            return ""
    db.save_recurring(new, book.path)
    return f"Saved. I add it on day {new['day']} of each month, from next month."
