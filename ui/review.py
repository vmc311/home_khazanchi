"""The Sunday review. It opens only when the book has enough entries."""
import importlib.util
from datetime import date, timedelta

import streamlit as st

from core import db, ledger, review, speech, lang
from core import facts as told
from ui import draw_review, parts, player, question
from ui.common import Book, go, plain

state = st.session_state
PARTS = ("This week", "Explore")


def voice_button(label: str, script: str, key: str, book: Book | None = None) -> None:
    """Speak only after a tap, because other people may be in the room."""
    if st.button(label, key=key, icon=":material/volume_up:"):
        if sound := player.clip(script, book):
            st.audio(sound, format="audio/mp3", autoplay=True)
        else:
            st.caption("You can read it on the screen.")


def screen(book: Book) -> None:
    """Two parts: the finished week, and the family's own questions about all months."""
    part = st.segmented_control("Part of the review", PARTS, default=PARTS[0], key="review-part",
                                label_visibility="collapsed") or PARTS[0]
    if part == PARTS[0]:
        this_week(book)
    elif importlib.util.find_spec("ui.explore"):
        from ui import explore
        explore.screen(book)


def this_week(book: Book) -> None:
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

    st.subheader(f"Extra {when}")
    if running:
        st.caption("This week is not finished.")
    elif facts["partial"]:
        st.caption(f"This review is partial. You logged {facts['days']} of 7 days.")
    lines = speech.review_parts(facts, named == "last week")
    with st.container(key="pane-hero"):
        st.html(draw_review.hero(facts, f"{week:%d %b} to {week + timedelta(days=6):%d %b}"))
        if not running:
            player.listen(f"Listen in {lang.name()}", lines, "hear_review", book)
    with st.container(key="pane-win"):
        st.html(draw_review.win(facts["win"]))
    if choices and not running:
        next_step(book, week, facts, choices, chosen, named)
    question.card(book)
    with st.expander("See the details"):
        details(book, week, facts, lines, named, running)


def next_step(book: Book, week: date, facts: dict, choices: list[dict], chosen: dict | None,
              named: str) -> None:
    """The one thing to do. After the Sunday, the week of the step has started already."""
    often = {x["group"]: speech.habit_text(x) for x in facts["often"]}

    def words(s: dict) -> str:
        habit = f" ({often[s['group']]})" if s["group"] in often else ""
        return f"{s['group']}, about {ledger.rupees(s['value'])}{habit}"
    with st.container(key="pane-step"):
        st.html(draw_review.title(f"{'This' if named == 'last week' else 'Next'} week, one time less"))
        pick = st.radio("Choose together", choices, label_visibility="collapsed",
                        format_func=words,
                        index=choices.index(facts["step"]))
        if st.button("Keep this step", type="primary", width="stretch"):
            facts["step"] = pick
            db.save_review(week, facts, speech.review_script(facts, named == "last week"), book.path)
            st.rerun()
        if chosen:
            st.caption(f"Saved: {chosen['group']}. The next review checks it.")


def details(book: Book, week: date, facts: dict, lines: list[dict], named: str, running: bool) -> None:
    """What the first part leaves out, and where each number comes from."""
    if (last := facts["last_step"]) and not running:
        st.html(draw_review.last_step(last))
    st.html(draw_review.extras(facts, named))
    if facts["once"]:
        st.caption(f"{plain(ledger.rupees(facts['once']))} is not in this list. "
                   "You told me that it was one time.")
    if keep := [x["group"].lower() for x in [*facts["leaks"], *facts["often"]]
                if x["group"] in facts["kept"]]:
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
        st.caption("Only delivery, cabs, eating out, shopping and fun.")
    st.html(draw_review.split(facts["total"], facts["group_total"]))
    st.html(draw_review.title("How the app works this out"))
    st.write("- **Usual** is the middle value of your last four weeks.\n"
             "- **Extra** is this week minus the usual. It counts from ₹100 and 20% above usual.\n"
             "- A kind that is lower than usual is not taken off the total.\n"
             "- Only delivery, cabs, eating out, shopping and fun can be extra. "
             "Rent, health, baby and school costs never are, and no payment that the app adds each month.\n"
             "- Extra is money to look at. It is not a saving yet.\n"
             "- Python does all the sums. Sarvam only hears, reads and speaks.")
    if not running:
        st.html(draw_review.title("What the voice says"))
        st.html(draw_review.spoken(lines))
