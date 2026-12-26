"""The Sunday review. It opens only when the book has enough entries."""
import hashlib
import itertools
from datetime import timedelta
from pathlib import Path

import streamlit as st

import config
from core import db, ledger, plan, review, sarvam, speech
from core import facts as told
from ui import deals, draw_review, parts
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
        return
    today = book.today
    current, latest = review.monday_of(today), review.review_week(today)
    weeks = [w for w in dict.fromkeys([latest, current])
             if review.days_logged(book.expenses, book.quiet, w)]
    if not weeks:
        st.info("No entries in the last two weeks. Log today, and the review starts again.")
        return
    sunday = today.weekday() == 6
    week = weeks[0]
    if len(weeks) > 1:
        week = st.segmented_control(
            "Week", weeks, default=weeks[0], label_visibility="collapsed",
            format_func=lambda w: "This week so far" if w == current and not sunday
            else "Sunday review") or weeks[0]
    running = week == current and not sunday

    previous = db.load_step(week - timedelta(days=7), book.path)
    known = db.facts(book.path)
    facts = review.facts(book.expenses, week, book.profile or {}, book.quiet, book.moves, previous,
                         told.kept(known), told.once(known, book.expenses))
    choices = review.steps(facts)
    chosen = db.load_step(week, book.path)
    if chosen:
        facts["step"] = next((s for s in choices if s["group"] == chosen["group"]), facts["step"])

    st.subheader(f"{week:%d %b} to {week + timedelta(days=6):%d %b}")
    if running:
        st.caption("This week is not finished. The full review comes on Sunday.")
    elif facts["partial"]:
        st.caption(f"This review is partial. You logged {facts['days']} of 7 days.")
    script = speech.review_script(facts)
    with st.container(key="pane-hear"):
        st.html(f'<div class="pair"><span>Spent in total this week{" so far" if running else ""}</span>'
                f"<b>{ledger.rupees(facts['total'])}</b></div>")
        if not running:
            voice_button("Listen in Tamil", script, "hear_review", book)
            st.caption("The numbered cards follow the voice.")

    # the cards have the order of speech.review_script. A running week has no voice.
    place = itertools.count(1)

    def number() -> int | None:
        return None if running else next(place)

    goal = (book.profile or {}).get("goal")
    with st.container(key="pane-win"):
        st.html(draw_review.win(facts["win"], number(), goal and goal.get("target") and (
            plan.goal_total(goal, book.moves), goal["target"])))
    if (last := facts["last_step"]) and not running:
        with st.container(key="pane-last"):
            # the voice says nothing about a step that it cannot check
            st.html(draw_review.last_step(last, None if last["status"] == "unknown" else number()))

    st.subheader("Where money leaked")
    if not facts["leaks"]:
        with st.container(key="pane-leaks"):
            st.html(draw_review.head("No large leak this week.", number()))
    largest = max((max(x["week"], x["usual"] or 0) for x in facts["leaks"]), default=0)
    for i, x in enumerate(facts["leaks"]):
        with st.container(key=f"pane-leak-{i}"):
            st.html(draw_review.leak(x, largest, number()))
    if facts["once"]:
        st.caption(f"{plain(ledger.rupees(facts['once']))} is not in this list. "
                   "You told me that it was one time.")
    if keep := [x["group"].lower() for x in facts["leaks"] if x["group"] in facts["kept"]]:
        st.caption(f"You want to keep {' and '.join(keep)}, so I offer no step for it.")

    if choices and not running:
        with st.container(key="pane-step"):
            st.html(draw_review.head("One step for next week", number()))
            pick = st.radio("Choose together", choices, format_func=speech.step_text,
                            index=choices.index(facts["step"]))
            st.html(draw_review.step(next(x["orders"] for x in facts["leaks"]
                                          if x["group"] == pick["group"])))
            if st.button("Keep this step", type="primary", width="stretch"):
                facts["step"] = pick
                db.save_review(week, facts, speech.review_script(facts), book.path)
                st.rerun()
            if chosen:
                st.caption(f"Saved: {chosen['group']}. The next review checks it.")

    if found := deals.waiting(book):
        with st.container(key="pane-deals-link"):
            st.html(f'<div class="mid">{len(found)} checked {"deal" if len(found) == 1 else "deals"}'
                    " for what you already pay</div>"
                    "<small>The app gets no commission.</small>")
            if st.button("See the deals", width="stretch"):
                go("Deals")

    weeks_seen = review.last_weeks(review.tag(book.expenses), week)
    if len(weeks_seen) > 1:
        st.subheader("Week by week")
        with st.container(key="pane-coins"):
            st.html(parts.coins([(f"{w:%d %b}", v) for w, v in weeks_seen]))
            st.caption("Delivery, cabs, eating out, shopping and fun. Gold is this review.")

    if facts["range"]:
        low, high = facts["range"]["low"], facts["range"]["high"]
        st.subheader("Weekly range")
        about = round(facts["group_total"], -2)
        st.html(parts.ticks(about / max(high, about)) + parts.ends(
            f"This week: about {ledger.rupees(about)}",
            f"Range: {ledger.rupees(low)} to {ledger.rupees(high)}"))
        st.caption("Money you do not spend can go to your goal.")
    with st.expander("How does the app work this out?"):
        st.write("- **Usual** is the middle value of your last four weeks.\n"
                 "- A **leak** is ₹100 and 20% more than usual, or three or more orders in a week.\n"
                 "- Rent, health, baby and school costs are never leaks.\n"
                 "- Income and transfers are not expenses.\n"
                 "- A leak is money to look at. It is not a saving yet.\n"
                 "- Python does all the sums. Sarvam only hears, reads and speaks.")
        st.text(script)
