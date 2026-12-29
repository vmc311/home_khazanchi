"""The first visit, once for each book. A new family says who they are and what they save for."""
import hashlib
from dataclasses import replace
from datetime import date

import streamlit as st

import config
from core import books, db, home, ledger, sarvam
from ui import hub, parts, signals, theme
from ui.common import DEMO, Book, go, just_spoken, plain, sarvam_call
from ui.log import PROMISE

state = st.session_state
MOMENT = "After dinner"             # the same start value as the form behind the icon
KEEP_LINK = ("Keep the link of this page. It is the only key to your book. "
             "Anyone who has the link can open the book.")
SENTENCE = "auto ku 80, Swiggy la 450"
EXAMPLE = [("Auto", "Transport", 80), ("Swiggy", "Restaurants", 450)]
# tight, so that both buttons show on a phone without a scroll; the steps land one after the other
EXAMPLE_CSS = """<style>
.promise{margin-block-start:8px!important}
.st-key-pane-example{padding:14px 20px!important}
.st-key-pane-example .stHtml>div+div{margin-block-start:10px}
.st-key-pane-example .stHtml>div:last-child{border-block-start:1px solid var(--line);margin-block-start:4px;padding-block-start:10px}
.st-key-pane-example .heard{line-height:1.6}
.st-key-pane-example .got{margin-block-start:0}
.st-key-pane-example .got>div{padding-block:6px}
.st-key-pane-example .got strong{line-height:1.3}
.st-key-pane-example .sig-top{gap:14px}
.st-key-pane-example .sig-line{margin-block-start:4px}
@media (prefers-reduced-motion:no-preference){
  .st-key-pane-example .stHtml>div{animation:enter .24s cubic-bezier(.22,1,.36,1) backwards}
  .st-key-pane-example .stHtml>div:nth-child(2){animation-delay:.2s}
  .st-key-pane-example .stHtml>div:nth-child(3){animation-delay:.4s}}
</style>"""


def name_of(book: Book, what: str) -> str:
    """Session keys carry the path, so two books never mix."""
    return f"welcome-{what}-{book.path}"


def needed(book: Book) -> bool:
    if book.is_demo or book.profile or not book.entries.empty:
        return False
    return not db.hidden_count(book.path) and not was_skipped(book)


def was_skipped(book: Book) -> bool:
    """The book remembers a skip with its nudges, because a skip is not a profile."""
    return db.nudged_recently("welcome", date(2000, 1, 1), book.path)     # on any day since then


def skip_button(book: Book) -> None:
    if st.button("Log an expense first", type="tertiary", width="stretch"):
        db.add_nudge("welcome", book.today, book.path)
        clear(book)
        if not books.is_local():
            state.flash = KEEP_LINK
        go("Log")


def screen(book: Book) -> None:
    """Two ways in, then the talk. Saves the profile, then opens the Log page."""
    talk = state.get(name_of(book, "talk"))
    if talk:
        part = next_part(talk, state[name_of(book, "skipped")])
    else:
        part = "first" if state.get(name_of(book, "started")) else "start"
    with st.container():                    # keeps its place, as in app.py
        if state.get(name_of(book, "part"), "start") != part:
            theme.scroll_up(f"welcome-{part}")
    state[name_of(book, "part")] = part
    if part == "start":
        start(book)
    elif part == "first":
        first(book)
    elif part:
        question(book, talk, part)
    else:
        confirm(book, talk)


def next_part(talk: home.HomeTalk, skipped: set[str]) -> str:
    """The one question to ask now. After a skipped goal part, the rest of the goal is no use."""
    for part in home.missing(talk):
        if part not in skipped:
            return part
        if part != "members":
            break
    return ""


def example() -> str:
    """One made-up sentence, what the book writes, and what it notices. No Sarvam call."""
    rows = [{"merchant": m, "category": c, "amount": a} for m, c, a in EXAMPLE]
    wrote = [(config.ICONS[r["category"]], r["merchant"], r["category"], r["amount"]) for r in rows]
    extra = signals.signal("extra", "", 450, "more on food delivery",
                           "₹1,350 this week. A usual week is ₹900.", word="It notices extra spending")
    return (f"<div><small>For example, you say</small>{signals.heard(SENTENCE, rows)}</div>"
            f"<div><small>It writes</small>{signals.got(wrote)}</div><div>{extra}</div>")


VALUE = (("📝", "Plan", "Income, budgets, bills and your goal"),
         ("🎙️", "Talk", "Say or type spends in Hindi, Tamil or English, or add a bill or UPI screenshot"),
         ("📊", "Track", "Cash flow, and budget against actual spending"),
         ("🌱", "Improve", "A Sunday review in your language, one step to take, and deals to check"))


LANDING_CSS = """<style>
.hero{font-size:2.4rem!important;line-height:1.12!important;margin:16px 0 8px!important}
.gain{padding:14px 0;border-block-start:1px solid var(--line)}
.gain b{display:block;font-size:1.1rem}
</style>"""
GAINS = [("No more month-end mystery", "See where your salary went, without typing into a spreadsheet."),
         ("Spend with confidence", "Know how you stand against your budget before the month runs out."),
         ("Keep more of what you earn", "Get clear next steps from your own spending."),
         ("Coming soon", "Khazanchi for small businesses, and a net worth and investment tracker "
          "for individuals and families.")]


def start(book: Book) -> None:
    """The first screen: what the family gets, and two ways in."""
    st.html(LANDING_CSS)
    st.html(f'<h2 class="hero">Your income, with a khazanchi {parts.COIN} watching over it.</h2>'
            "<p>Money companion for individuals and families. Just say what you spent in Hindi, Tamil or English. More regional languages coming soon.</p>")
    st.html("".join(f'<div class="gain"><b>{a}</b>{b}</div>' for a, b in GAINS))
    if st.button("Try the demo", type="primary", width="stretch"):
        state.view = DEMO
        st.rerun()
    if st.button("Start our book", type="tertiary", width="stretch"):
        state[name_of(book, "started")] = True
        st.rerun()
    st.caption("Made in India 🇮🇳 · Powered by Sarvam AI")


def first(book: Book) -> None:
    turn = state.get(name_of(book, "turn"), 0)
    st.html('<h2 class="promise">Tell me about your home. '
            f"<b>A good khazanchi {parts.COIN} knows the family.</b></h2>")
    st.write("Say your names, one goal, the amount and the time. For example:")
    st.caption("“We are Asha and Rahul. We want a school fund of 60000 in 2 years.”")
    st.caption("“Naanga Meena, Karthik. Bike vaanganum, onnara latcham, oru varushathula.”")
    audio = st.audio_input("Tap the coin and speak", sample_rate=16000,
                           key=name_of(book, f"audio{turn}"))
    typed = st.text_input("Or type it", placeholder="We are Asha and Rahul...", max_chars=500,
                          key=name_of(book, f"typed{turn}")).strip()
    spoken = just_spoken(audio, "welcome")
    if st.button("Tell Khazanchi", type="primary", width="stretch") or spoken:
        if audio or typed:
            listen(book, audio.getvalue() if audio else b"", typed)
        else:
            st.warning("Speak or type a sentence first.")
    st.caption("Sarvam receives your voice and your text to understand them. "
               "The book keeps nothing until you confirm it.")
    skip_button(book)


def listen(book: Book, sound: bytes, typed: str) -> None:
    """Hear and read once. If a call fails, the questions still work by hand."""
    heard = typed
    if sound:
        key = name_of(book, f"heard-{hashlib.sha256(sound).hexdigest()}")
        if key not in state:                        # one recording is paid for once
            text = sarvam_call(sarvam.transcribe, sound, book=book)
            if text is not None:
                state[key] = text.strip()
        heard = state.get(key, typed or None)       # typed words help if hearing fails
        if heard == "":
            st.warning("I heard no words. Speak again, or type it.")
            return
    talk = sarvam_call(home.parse_home, heard, book=book) if heard else None
    state[name_of(book, "skipped")] = set()
    state[name_of(book, "heard")] = heard or ""
    state[name_of(book, "talk")] = talk or home.HomeTalk(status="failed")   # last: it opens the page
    st.rerun()


def understood(talk: home.HomeTalk) -> list[str]:
    lines = []
    if talk.members:
        lines.append(f"Family: {home.together(talk.members)}")
    if talk.goal_name:
        lines.append(f"Goal: {talk.goal_name}")
    if talk.goal_amount:
        lines.append(f"Amount: {ledger.rupees(talk.goal_amount)}")
    if talk.goal_months:
        lines.append(f"Time: {talk.goal_months} {'month' if talk.goal_months == 1 else 'months'}")
    return lines


def show_heard(book: Book, talk: home.HomeTalk) -> None:
    if talk.status == "failed":
        st.info("I could not read that. A few short questions will do. You can skip each one.")
    if heard := state.get(name_of(book, "heard")):
        st.text(f"Heard: {heard}")


ASK = {"members": "Who is in your home?", "goal_name": "What is your one goal?",
       "goal_amount": "How much do you need?", "goal_months": "In how many months?"}


def field(part: str, talk: home.HomeTalk, key: str):
    """One input. The question and the confirm screen both use it."""
    if part == "members":
        return st.text_input("Names, with a comma between them", ", ".join(talk.members),
                             placeholder="Asha, Rahul", max_chars=200, key=key)
    if part == "goal_name":
        return st.text_input("Goal", talk.goal_name, placeholder="School fund", max_chars=40,
                             key=key)
    if part == "goal_amount":
        return st.number_input("Amount you need (₹)", 0, home.MOST_AMOUNT, talk.goal_amount,
                               step=1000, placeholder="60000", key=key)
    return st.number_input("Months", 0, home.MOST_MONTHS, talk.goal_months, step=1,
                           placeholder="24", key=key)


def read_field(part: str, value) -> tuple[object, str]:
    """The checked value, and what to correct if it cannot be used."""
    if part == "members":
        problem = home.names_problem(value)
        return ([], problem) if problem else (home.clean_members(home.split_names(value)), "")
    if part == "goal_name":
        name = home.clean_goal(value)
        return name, "" if name or not value.strip() else "Use a short name without long numbers."
    return value or None, ""


def question(book: Book, talk: home.HomeTalk, part: str) -> None:
    show_heard(book, talk)
    if lines := understood(talk):
        with st.container(key="pane-understood"):
            st.html("<small>So far</small>" + parts.points(lines))
    turn = state.get(name_of(book, "turn"), 0)
    with st.form(name_of(book, f"form-{part}")):
        st.subheader(ASK[part])
        value = field(part, talk, name_of(book, f"{part}{turn}"))
        if part == "goal_months":
            st.caption("2 years is 24 months.")
        done = st.form_submit_button("Next", type="primary", width="stretch")
        skip = st.form_submit_button("Skip", width="stretch")
    if skip:
        state[name_of(book, "skipped")].add(part)
        st.rerun()
    if done:
        good, problem = read_field(part, value)
        if good:
            state[name_of(book, "talk")] = replace(talk, **{part: good})
            st.rerun()
        st.warning(problem or "Fill this in, or tap Skip.")


def confirm(book: Book, talk: home.HomeTalk) -> None:
    show_heard(book, talk)
    turn = state.get(name_of(book, "turn"), 0)
    problems = []
    with st.container(key="pane-confirm"):
        st.subheader("Is this right?")
        for part in home.PARTS:
            good, problem = read_field(
                part, field(part, talk, name_of(book, f"confirm-{part}{turn}")))
            talk = replace(talk, **{part: good})
            if problem:
                st.warning(problem)
                problems.append(problem)
        gaps = home.missing(talk)
        if "members" in gaps and not problems:
            st.caption(f"Without names, the book uses {home.together(config.MEMBERS)}.")
        if home.goal(talk) is None:
            st.caption("A goal needs a name, an amount and months. Without all three, I save no "
                       "goal. You can add it later, behind the icon at the top.")
    if not books.is_local():
        st.info(KEEP_LINK)
    if st.button("This is us", type="primary", width="stretch") and not problems:
        save(book, talk)
    if st.button("Start again", width="stretch"):
        clear(book)
        state[name_of(book, "turn")] = turn + 1     # new inputs, without the old words
        state[name_of(book, "started")] = True      # back to the talk, not to the first screen
        st.rerun()


def save(book: Book, talk: home.HomeTalk) -> None:
    changes = {"space": home.together(talk.members) or config.SPACE_NAME,
               "members": talk.members or list(config.MEMBERS), "cut": 15, "moment": MOMENT,
               "language": talk.language}
    if goal := home.goal(talk):
        changes["goal"] = goal
    book.save_profile(**changes)
    clear(book)
    hello = f"Welcome, {plain(changes['space'])}." if talk.members else "Your book is ready."
    state.flash = f"{hello} Now say your first expense."
    go("Plan")


def clear(book: Book) -> None:
    """Forget the talk. Nothing that the family said stays in the visit."""
    mine = [k for k in state if str(k).startswith("welcome-") and str(k).endswith(book.path)]
    for key in mine:
        if key != name_of(book, "turn"):
            state.pop(key, None)
