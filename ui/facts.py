"""What the family told us. They can see, change and delete each fact."""
from datetime import date

import streamlit as st

from core import asker, db
from core import facts as told
from ui.common import Book, plain
from ui.question import answer, set_monthly

state = st.session_state


def section(book: Book) -> None:
    """A part of the More page."""
    known = db.facts(book.path)
    st.subheader("What you told me")
    if known:
        st.caption("I use these to understand your entries. Tap one to change or delete it.")
        with st.container(key="pane-rows-facts"):
            for f in known:
                said = date.fromisoformat(f["said_on"])
                small = f"{told.KINDS.get(f['kind'], '')} · {said:%d %b}"
                if st.button(f"{plain(told.sentence(f))} :small[{plain(small)}]",
                             key=f"facts-{f['id']}", width="stretch"):
                    change(book, f)
    else:
        st.write("Nothing yet. I ask one short question a day on the Talk page.")
    if old := unanswered(book, known):
        if st.button("Answer an earlier question", icon=":material/history:", width="stretch"):
            earlier(book, old)


@st.dialog("What you told me")
def change(book: Book, f: dict) -> None:
    st.write(plain(told.sentence(f)))
    labels = dict(told.OPTIONS.get(f["kind"], []))
    values = list(labels)
    pick = st.radio("Choose the right answer", values, format_func=labels.get,
                    index=values.index(f["value"]) if f["value"] in values else None,
                    key=f"facts-pick-{book.path}-{f['id']}-{f['value']}")
    if f["kind"] == "repeat":
        st.caption("Yes adds a monthly entry from next month. No pauses it.")
    if st.button("Save answer", type="primary", width="stretch") and pick:
        db.save_fact(f["kind"], f["subject"], pick, book.today, book.path)
        note = set_monthly(book, f["subject"], pick == "yes") if f["kind"] == "repeat" else ""
        state.flash = note or "Saved."
        st.rerun()
    if st.button("Delete this fact", width="stretch"):
        db.delete_fact(f["id"], book.path)
        state.flash = ("Deleted. I will not ask this again. A monthly entry stays until you "
                       "delete it below." if f["kind"] == "repeat" and f["value"] == "yes"
                       else "Deleted. I will not ask this again.")
        st.rerun()


def unanswered(book: Book, known: list[dict]) -> list[asker.Question]:
    """Skipped questions, and answers that the family deleted. They can still answer them."""
    have = {(f["kind"], asker.fold(f["subject"])) for f in known}
    closed = [q["key"] for q in db.questions(book.path) if q["status"] != "open"]
    if not closed:
        return []
    recurring = db.recurring(book.path)
    found = [asker.build(k, book.entries, recurring, book.members, book.today) for k in closed]
    return [q for q in found if q and (q.kind, asker.fold(q.subject)) not in have]


@st.dialog("Earlier question")
def earlier(book: Book, old: list[asker.Question]) -> None:
    texts = {q.key: q for q in old}
    key = st.selectbox("Question", list(texts), format_func=lambda k: texts[k].text,
                       key=f"facts-earlier-{book.path}")
    q = texts[key]
    st.write(plain(q.text))
    labels = dict(q.options)
    pick = st.radio("Your answer", list(labels), format_func=labels.get, index=None,
                    key=f"facts-earlier-{book.path}-{key}")
    if st.button("Save answer", type="primary", width="stretch") and pick:
        answer(book, q, pick)
        st.rerun()
