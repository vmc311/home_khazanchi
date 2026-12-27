"""The Sunday review. It opens only when the book has enough entries."""
import hashlib
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

import config
from core import db, ledger, review, sarvam, speech
from core import facts as told
from ui import draw_review, parts, question
from ui.common import Book, go, plain, sarvam_call

state = st.session_state
DEMO_AUDIO = Path(__file__).parent.parent / "assets" / "audio"


def voice_button(label: str, script: str, key: str, book: Book | None = None) -> None:
    """Speak only after a tap, because other people may be in the room."""
    name = hashlib.sha256(f"{config.TTS_MODEL}{config.TTS_VOICE}{script}".encode()).hexdigest()
    ready = DEMO_AUDIO / f"{name[:24]}.mp3"
    if st.button(label, key=key, icon=":material/volume_up:"):
        if name not in state:
            sound = ready.read_bytes() if ready.exists() else sarvam_call(
                sarvam.speak, script, book=book)
            if sound:
                state[name] = sound
        if name in state:
            st.audio(state[name], format="audio/mp3", autoplay=True)
        else:
            st.caption("You can read it on the screen.")


def screen(book: Book) -> None:
    if left := book.days_to_insights:
        have = review.FULL_WEEK - left
        st.subheader("First, fill the book")
        st.write("The review comes from your entries. With too few entries, it would be a guess.")
        st.progress(have / review.FULL_WEEK,
                    text=f"{have} of {review.FULL_WEEK} days logged. "
                         "You can also add earlier days from memory.")
        if st.button("Log an expense", type="primary", width="stretch"):
            go("Log")
        question.card(book)             # a payment to a person can need a name after one day
        return
    today = book.today
    current, latest = review.monday_of(today), review.review_week(today)
    weeks = [w for w in dict.fromkeys([latest, current])
             if review.days_logged(book.expenses, book.quiet, w)]
    if not weeks:
        st.info("No entries in the last two weeks. Log today, and the review starts again.")
        question.card(book)
        return
    sunday = today.weekday() == 6
    week = weeks[0]
    if len(weeks) > 1:
        week = st.segmented_control(
            "Week", weeks, default=weeks[0], label_visibility="collapsed",
            format_func=lambda w: "This week so far" if w == current and not sunday
            else "Sunday review") or weeks[0]
    running = week == current and not sunday
    named = "this week" if week == current else "last week"
    when = "this week so far" if running else named

    previous = db.load_step(week - timedelta(days=7), book.path)
    known = db.facts(book.path)
    facts = review.facts(book.expenses, week, book.profile or {}, book.quiet, book.moves, previous,
                         told.kept(known), told.once(known, book.expenses))
    choices = review.steps(facts)
    chosen = db.load_step(week, book.path)
    if chosen:
        facts["step"] = next((s for s in choices if s["group"] == chosen["group"]), facts["step"])

    st.subheader(f"What leaked {when}?")
    if running:
        st.caption("This week is not finished.")
    elif facts["partial"]:
        st.caption(f"This review is partial. You logged {facts['days']} of 7 days.")
    script = speech.review_script(facts)
    with st.container(key="pane-hero"):
        st.html(draw_review.hero(facts["leaks"], f"{week:%d %b} to {week + timedelta(days=6):%d %b}"))
        if not running:
            voice_button("Listen in Tamil", script, "hear_review", book)
    st.html(draw_review.win(facts["win"]))
    if choices and not running:
        next_step(book, week, facts, choices, chosen)
    question.card(book)
    with st.expander("See the details"):
        details(book, week, facts, script, named, running)


def next_step(book: Book, week: date, facts: dict, choices: list[dict], chosen: dict | None) -> None:
    """The one thing to do. The voice says the same step in more words."""
    with st.container(key="pane-step"):
        st.html(draw_review.title("Next week, one time less"))
        pick = st.radio("Choose together", choices, label_visibility="collapsed",
                        format_func=lambda s: f"{s['group']}, about {ledger.rupees(s['value'])}",
                        index=choices.index(facts["step"]))
        if st.button("Keep this step", type="primary", width="stretch"):
            facts["step"] = pick
            db.save_review(week, facts, speech.review_script(facts), book.path)
            st.rerun()
        if chosen:
            st.caption(f"Saved: {chosen['group']}. The next review checks it.")


def details(book: Book, week: date, facts: dict, script: str, named: str, running: bool) -> None:
    """In the order of speech.review_script, then what the voice does not say."""
    if (last := facts["last_step"]) and not running:
        st.html(draw_review.last_step(last))
    st.html(draw_review.leaks(facts["leaks"], named))
    if facts["once"]:
        st.caption(f"{plain(ledger.rupees(facts['once']))} is not in this list. "
                   "You told me that it was one time.")
    if keep := [x["group"].lower() for x in facts["leaks"] if x["group"] in facts["kept"]]:
        st.caption(f"You want to keep {' and '.join(keep)}, so I offer no step for it.")
    if facts["range"]:
        low, high = facts["range"]["low"], facts["range"]["high"]
        st.html(draw_review.week_range(facts["group_total"], low, high,
                                       "this week so far" if running else named))
        st.caption(f"The top is your usual week. The bottom is {(book.profile or {}).get('cut', 15)}% less.")
    weeks_seen = review.last_weeks(review.tag(book.expenses), week)
    several = len(weeks_seen) > 1
    st.html(draw_review.title("Week by week" if several else "What you spent"))
    if several:
        st.html(parts.coins([(f"{w:%d %b}", v) for w, v in weeks_seen]))
        st.caption("Only the kinds that can leak: delivery, cabs, eating out, shopping and fun.")
    st.html(draw_review.split(facts["total"], facts["group_total"]))
    st.html(draw_review.title("How the app works this out"))
    st.write("- **Usual** is the middle value of your last four weeks.\n"
             "- A **leak** is ₹100 and 20% more than usual, or three or more orders in a week "
             "without the largest one. The app takes the larger sum.\n"
             "- Rent, health, baby and school costs are never leaks.\n"
             "- A leak is money to look at. It is not a saving yet.\n"
             "- Python does all the sums. Sarvam only hears, reads and speaks.")
    st.html(draw_review.title("What the voice says"))
    st.text(script)
