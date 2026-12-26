"""Family, goal, recurring entries, categories, reminder, export and privacy."""
from datetime import time

import pandas as pd
import streamlit as st

import config
import onboarding
from core import books, db, demo, ledger, reminder
from ui import facts
from ui.common import DEMO, Book, entry_fields, forget, pair, plain
from ui.log import blank

state = st.session_state


@st.dialog("Recurring entry")
def recurring_form(book: Book, r: dict | None = None) -> None:
    key = f"r{r['id'] if r else 'new'}-{state.get('edits', 0)}-"
    now = r or {"freq": "monthly", "day": min(book.today.day, 28), "active": True,
                "start": book.today.isoformat(), "entry": blank(book, book.members[0])}
    freq = st.segmented_control("Repeats", ["monthly", "daily"], default=now["freq"],
                                format_func={"monthly": "Every month", "daily": "Every day"}.get,
                                key=f"{key}freq") or now["freq"]
    day = now["day"] or 1
    if freq == "monthly":
        day = st.number_input("Day of the month (1 to 28)", 1, 28, day, key=f"{key}day")
    entry = entry_fields(book, {**now["entry"], "spent_on": now["start"]}, key)
    st.caption("The date is the first day that the app may add this entry.")
    active = st.toggle("Active", bool(now["active"]), key=f"{key}on")
    if st.button("Save recurring entry", type="primary", width="stretch"):
        if gap := ledger.missing(entry, book.accounts):
            st.error(f"Fill in: {', '.join(gap)}.")
            return
        start = entry.pop("spent_on")
        keep = {k: entry.get(k) for k in db.COLUMNS if k != "spent_on"}
        db.save_recurring({**now, "freq": freq, "day": day, "active": active, "start": start,
                           "entry": keep}, book.path)
        state.edits = state.get("edits", 0) + 1
        state.pop("ran", None)
        st.rerun()
    if r and st.button("Delete recurring entry", width="stretch"):
        db.delete_recurring(r["id"], book.path)
        state.edits = state.get("edits", 0) + 1
        state.flash = "Deleted. The entries that it made stay in the book."
        st.rerun()


def recurring(book: Book) -> None:
    st.subheader("Recurring entries")
    st.caption("For rent, EMIs, school fees or salary. The app adds them when you open the book.")
    if st.button("Add a recurring entry", icon=":material/add:", width="stretch"):
        recurring_form(book)
    items = db.recurring(book.path)
    if not items:
        return
    with st.container(key="pane-rows-recurring"):
        for r in items:
            e = r["entry"]
            name = e.get("merchant") or e.get("note") or e.get("category") or "Transfer"
            when = "Every day" if r["freq"] == "daily" else f"Day {r['day']} of each month"
            small = when + ("" if r["active"] else " · Paused")
            icon = config.ICONS.get(e.get("category") or "transfer", config.PLAIN_ICON)
            if st.button(f"**{plain(name)}** *{plain(ledger.rupees(e['amount']))}* "
                         f":small[{plain(small)}]", key=f"recurring-{r['id']}",
                         icon=icon, width="stretch"):
                recurring_form(book, r)


def categories(book: Book) -> None:
    own = (book.profile or {}).get("categories", [])
    with st.expander("Your own categories"):
        name = " ".join(st.text_input("New category", placeholder="Household help",
                                      max_chars=30).split())
        if st.button("Add category") and name:
            taken = [*book.categories("expense"), *config.INCOME]
            if name.lower() in (c.lower() for c in taken):
                st.error("This category exists already.")
            else:
                book.save_profile(categories=[*own, name])
                st.rerun()
        if own:
            gone = st.selectbox("Remove a category", own)
            if st.button("Remove category"):
                if (book.entries.category == gone).any():
                    st.error("Entries use this category. Change them first.")
                else:
                    budgets = (book.profile or {}).get("budgets", {})
                    book.save_profile(categories=[c for c in own if c != gone],
                                      budgets={k: v for k, v in budgets.items() if k != gone})
                    st.rerun()


def export(book: Book) -> None:
    names = book.account_names
    out = book.entries.copy()
    for column in ("account_id", "to_account_id"):
        out[column[:-3]] = ["" if pd.isna(i) else names.get(i, "") for i in out[column]]
    out = out[["spent_on", "kind", "amount", "category", "merchant", "account", "to_account",
               "to_member", "member", "note", "fee"]]
    # a spreadsheet must read text as text, not as a formula
    for column in ("category", "merchant", "account", "to_account", "to_member", "member", "note"):
        out[column] = [f"'{v}" if str(v or "")[:1] in ("=", "+", "-", "@") else v
                       for v in out[column]]
    st.subheader("Your data")
    st.download_button("Download all entries (CSV)", out.to_csv(index=False),
                       "home_khazanchi.csv", "text/csv", width="stretch")


def screen(book: Book) -> None:
    if book.is_demo and st.button("Start the demo again", width="stretch"):
        demo.build(book.path, book.today)
        forget()
        st.rerun()
    st.subheader("Family and goal")
    onboarding.form(book.path, book.profile)
    facts.section(book)
    recurring(book)
    categories(book)

    link = st.context.url or ""
    link = f"{link.split('?')[0]}?book={book.token}"
    if not books.is_local() and not book.is_demo:
        st.subheader("Invite your partner")
        st.write("Send this link. We both see the shared entries.")
        st.code(link, language=None)
        st.caption("The link works like a key. Anyone who has it can open this book. "
                   "Save it, because you need it to come back. This test host can lose files, "
                   "so download your CSV each week.")

    st.subheader("Reminder")
    moment = (book.profile or {}).get("moment")
    st.write(f"Pick a time for: {plain(moment.lower())}." if moment else "Pick a time each day.")
    daily = st.time_input("Each day", time(21, 0))
    sunday = st.time_input("Sunday review", time(19, 0))
    st.download_button("Add to my calendar",
                       reminder.calendar(daily, sunday, book.today,
                                         "" if books.is_local() or book.is_demo else link),
                       "khazanchi.ics", "text/calendar", width="stretch")
    export(book)

    used = db.usage(book.path, book.today.strftime("%Y-%m"))
    if used:
        st.subheader("Sarvam use this month")
        names = {"hear": "Hearing", "read": "Reading", "word": "Answers", "speak": "Speaking",
                 "bill": "Bill photos"}
        with st.container(key="pane-usage"):
            st.html("".join(pair(names.get(x["call"], x["call"]), x["rupees"],
                                 f"{x['times']} calls, {x['ms'] / 1000:.1f} seconds each")
                            for x in used))
        st.caption("Our estimate from Sarvam's list prices, before GST.")

    st.subheader("Privacy")
    st.write("Sarvam receives your voice, your text and your bill photos to read them. It also "
             "receives the nicknames of your accounts and the names of your family. When you tap "
             "to hear something, it receives that sentence, with its amounts. It does not receive "
             "your list of entries, your balances or the last 4 digits. The app sends no data to the "
             "companies in Deals. The app has no login yet, "
             "so everyone with this book sees all its entries.")
    if hidden := db.hidden_count(book.path):
        st.caption(f"{hidden} private or Business expenses from the older version stay in the "
                   "file, but this version does not show them.")
    if not book.is_demo and st.button("See the demo family", icon=":material/groups:",
                                      width="stretch"):
        state.view = DEMO
        st.rerun()
