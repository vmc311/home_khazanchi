"""Shared parts of the screens."""
import hashlib
import html
import os
import re
from dataclasses import dataclass, field
from datetime import date

import pandas as pd
import streamlit as st

import config
from core import db, ledger, review, sarvam, store
from ui import parts

# The tab bar: page, then icon and label. The page "More" opens from the icon at the top.
PAGES = {"Log": ("mic", "Talk"), "Entries": ("receipt_long", "Entries"),
         "Review": ("trending_up", "Review"), "Goal": ("savings", "Savings"),
         "Deals": ("sell", "Deals")}
OWN, DEMO = "My book", "Demo family"        # the two values of state.view


@dataclass
class Book:
    path: str
    token: str
    today: date
    is_demo: bool
    now: int = 12              # hour of the day in India
    profile: dict | None = None
    entries: pd.DataFrame = None
    expenses: pd.DataFrame = None
    quiet: set = field(default_factory=set)
    moves: list = field(default_factory=list)
    accounts: list = field(default_factory=list)

    def __post_init__(self):
        self.reload()

    def reload(self) -> None:
        self.profile = store.load_profile(self.path)
        self.entries = db.load_entries(self.path)
        self.expenses = db.expenses_of(self.entries)
        self.moves = db.goal_moves(self.path)
        self.accounts = db.accounts(self.path)
        # a day with only income or a transfer is a logged day too
        other = self.entries[(self.entries.kind != "expense") & self.entries.recurring_id.isna()]
        self.quiet = db.quiet_days(self.path) | set(other.spent_on)

    @property
    def members(self) -> list[str]:
        return (self.profile or {}).get("members") or config.MEMBERS

    @property
    def account_names(self) -> dict[int, str]:
        return {a["id"]: a["name"] + (f" ··{a['last4']}" if a["last4"] else "")
                for a in self.accounts}

    def categories(self, kind: str) -> list[str]:
        if kind == "income":
            return config.INCOME
        own = (self.profile or {}).get("categories", [])
        return [*config.CATEGORIES[:-1], *own, config.CATEGORIES[-1]]

    def save_profile(self, **changes) -> None:
        store.save_profile({**(self.profile or {}), **changes}, self.path)

    @property
    def days_to_insights(self) -> int:
        return review.days_to_insights(self.expenses, self.quiet)


def place(names, now: str, kind: str = "part"):
    """A container that belongs to one page only.

    Streamlit swaps elements by position, so the cards of the old page would stay between the
    new ones until the script ends. Here each page has its own position, and the old page is
    cleared first."""
    found = None
    for name in names:
        if name == now:
            found = st.container(key=f"{kind}-{name}")
        else:
            st.empty()
    return found


def go(page: str) -> None:
    """Open another page. The tab bar reads this before it is drawn."""
    st.session_state.goto = page
    st.rerun()


def forget() -> None:
    """Clear everything that belongs to one book."""
    for key in ("ask", "drafts", "after_save", "undo", "nudge", "flash", "month", "found", "found_note", "opened",
                "history", "explore"):
        st.session_state.pop(key, None)


WAIT = {"transcribe": "Hearing your words...", "speak": "Getting the voice ready...",
        "word_answer": "Finding the right words...", "read_bill": "Reading the bill. This can take 30 seconds.",
        "parse_expenses": "Reading what you said...", "parse_home": "Reading what you said...",
        "parse_savings": "Reading what you said...", "parse_reply": "Reading what you said...",
        "photo_text": "Reading the screenshot. This takes about 10 seconds.",
        "parse_question": "Looking in your book...",
        "parse_history": "Finding your payments...", "parse_answers": "Reading what you said..."}


def sarvam_call(work, *args, book: Book | None = None, meter: list | None = None, **kwargs):
    """Run one Sarvam request, note its cost, and show a plain message if it cannot run."""
    state = st.session_state
    if state.get("calls", 0) >= config.CALL_LIMIT:
        st.warning("This visit has used all its Sarvam calls. You can still fill in the form.")
        return None
    if not os.environ.get("SARVAM_API_KEY"):
        st.error("The Sarvam key is missing. Put it in the .env file.")
        return None
    name = {"transcribe": "hear", "word_answer": "ask"}.get(getattr(work, "__name__", ""), "")
    limit = config.DAILY_LIMITS.get(name)
    if book and not book.is_demo and limit:
        call = "word" if name == "ask" else name
        if db.calls_today(call, book.today, book.path) >= limit:
            st.warning("This book has reached its limit for today. You can still type.")
            return None
    state.calls = state.get("calls", 0) + 1
    lines: list = []
    mark = sarvam.METER.set(lines)
    try:
        with st.spinner(WAIT.get(getattr(work, "__name__", ""), "One moment...")):
            return work(*args, **kwargs)
    except Exception as exc:
        print("Sarvam call failed:", ascii(exc))       # full detail stays in the server log
        st.error("Sarvam did not answer. Try again, or fill in the form by hand.")
    finally:
        sarvam.METER.reset(mark)
        if meter is not None:
            meter += lines
        if book and lines:
            db.add_usage(lines, book.today, book.path)
    return None


def just_spoken(audio, name: str) -> bool:
    """True once for each new recording. To stop speaking is to send: nobody looks for a button.

    The mark comes before the call, so a call that fails does not repeat by itself."""
    if not audio:
        return False
    mark = hashlib.sha256(audio.getvalue()).hexdigest()
    if st.session_state.get(f"sent-{name}") == mark:
        return False
    st.session_state[f"sent-{name}"] = mark
    return True


def plain(text) -> str:
    """User text for a Markdown label, with nothing left that Markdown can act on."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|~$:<>&])", r"\\\1", " ".join(str(text or "").split()))


def esc(text) -> str:
    return html.escape(str(text or ""))


def pair(name: str, amount: float, note: str = "", share: float | None = None) -> str:
    """One line of HTML: a name, an amount, and an optional level."""
    meter = "" if share is None else parts.ticks(share, small=True)
    small = f"<small>{esc(note)}</small>" if note else ""
    return (f'<div style="padding-block:8px"><div class="pair"><span>{esc(name)}</span>'
            f"<b>{ledger.rupees(amount)}</b></div>{meter}{small}</div>")


def entry_fields(book: Book, row: dict, key: str) -> dict:
    """The fields of one entry. The check screen, the edit form and + all use this."""
    kinds = list(config.KINDS)
    kind = st.segmented_control("Type", kinds, default=row.get("kind", "expense"),
                                format_func=config.KINDS.get, key=f"{key}kind",
                                label_visibility="collapsed") or row.get("kind", "expense")
    out = {**row, "kind": kind}
    amount = row.get("amount")
    out["amount"] = st.number_input("Amount (₹)", 0.0, 9_999_999.0,
                                    None if not amount else float(amount), step=10.0,
                                    format="%.2f" if amount and amount % 1 else "%.0f",
                                    placeholder="How much?", key=f"{key}amount")
    names = book.account_names
    choices = [None, *names]

    def account(label: str, field_: str) -> int | None:
        now = row.get(field_)
        now = now if now in names else None
        return st.selectbox(label, choices, choices.index(now), key=f"{key}{field_}",
                            format_func=lambda i: names.get(i, "Not set"))

    if kind == "transfer":
        out["account_id"] = account("From account", "account_id")
        people = [("p", m) for m in book.members]
        targets = [None, *[("a", i) for i in names], *people]
        now = (("a", row["to_account_id"]) if row.get("to_account_id") in names
               else ("p", row["to_member"]) if row.get("to_member") else None)
        if now and now not in targets:
            targets.append(now)
        to = st.selectbox("To account or person", targets, targets.index(now), key=f"{key}to",
                          format_func=lambda t: "Not set" if t is None else
                          names[t[1]] if t[0] == "a" else t[1])
        out["to_account_id"] = to[1] if to and to[0] == "a" else None
        out["to_member"] = to[1] if to and to[0] == "p" else None
        out.update(category="", merchant="", fee=None)
    else:
        options = book.categories(kind)
        now = row.get("category")
        if now and now not in options and kind == row.get("kind", "expense"):
            options = [*options, now]
        start = options.index(now) if now in options else len(options) - 1
        out["category"] = st.selectbox("Category", options, start, key=f"{key}cat{kind}")
        out["merchant"] = st.text_input("Shop" if kind == "expense" else "From",
                                        row.get("merchant") or "", max_chars=80,
                                        key=f"{key}shop").strip()
        out["account_id"] = account("Account", "account_id")
        out.update(to_account_id=None, to_member=None)
    people = book.members
    if row.get("member") and row["member"] not in people:
        people = [*people, row["member"]]
    who = {"expense": "Who paid?", "income": "Who received it?", "transfer": "Who sent it?"}
    out["member"] = st.selectbox(who[kind], people,
                                 people.index(row["member"]) if row.get("member") else 0,
                                 key=f"{key}who")
    out["spent_on"] = st.date_input("Date", date.fromisoformat(row["spent_on"]),
                                    min_value=date(2000, 1, 1), max_value=book.today,
                                    key=f"{key}date").isoformat()
    out["note"] = st.text_input("Note", row.get("note") or "", max_chars=120,
                                key=f"{key}note").strip()
    if out["amount"]:
        out["amount"] = round(out["amount"], 2)
    if out.get("fee") and out["fee"] > (out["amount"] or 0):
        out["fee"] = None
    return out
