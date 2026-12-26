"""Speak or type, then check. Saving opens the entries page."""
import hashlib
from datetime import timedelta

import streamlit as st

import config
from core import daily, db, demo, ledger, review, sarvam
from ui import ask, deals, parts, question
from ui.common import Book, entry_fields, go, place, plain, sarvam_call

state = st.session_state
PROMISE = f'<h2 class="promise">Say it once. <b>Your khazanchi {parts.COIN} keeps count.</b></h2>'
# one line that slides on a phone, so that the examples do not push the page down
EXAMPLES_CSS = """<style>
.st-key-examples{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;gap:8px!important;
  inline-size:calc(100% + 40px)!important;max-inline-size:none!important;margin:-4px -20px -12px;padding:4px 20px}
.st-key-examples>*{flex:none!important;inline-size:auto!important}
.st-key-examples button{white-space:nowrap;box-shadow:none;border-color:var(--line)}
.st-key-examples button p{font-size:.9375rem;font-weight:500}
@media (min-width:40em){.st-key-examples{flex-wrap:wrap!important}}
</style>"""


def blank(book: Book, who: str) -> dict:
    return {"kind": "expense", "amount": None, "category": "Other", "merchant": "", "note": "",
            "fee": None, "member": who, "spent_on": book.today.isoformat(),
            "account_id": usual_account(book, who)}


def usual_account(book: Book, who: str) -> int | None:
    """The account that this person used last, else their first account."""
    mine = book.entries[(book.entries.member == who) & (book.entries.kind == "expense")
                        & book.entries.recurring_id.isna()]
    for i in mine.sort_values("id", ascending=False).account_id.dropna():
        return int(i)
    return next((a["id"] for a in book.accounts if a["holder"] == who), None)


def to_drafts(book: Book, rows: list[dict], who: str) -> list[dict]:
    ids = {a["name"]: a["id"] for a in book.accounts}
    out = []
    for r in rows:
        person = r.get("member") if r.get("member") in book.members else who
        named = ids.get(r.get("account"))
        out.append({**blank(book, person), **r, "member": person,
                    "account_id": named or usual_account(book, person),
                    "to_account_id": ids.get(r.get("to_account")),
                    "to_member": r.get("to_member") if r.get("to_member") in book.members
                    else None, "guessed": not named})
    return out


def start_check(book: Book, result, heard: str, source: str, who: str) -> None:
    state.status = result.status if result else "failed"
    state.drafts = to_drafts(book, result.rows, who) if result and result.rows else [
        blank(book, who)]
    state.heard, state.source, state.batch = heard, source, state.get("batch", 0) + 1
    st.rerun()


def save(book: Book, rows: list[dict], source: str) -> None:
    welcome = review.missed_days(book.expenses, book.quiet, book.today) > 0
    ids = db.add(rows, source, book.members[0], book.path)
    book.reload()
    state.after_save = {"ids": ids, "rows": rows, "welcome": welcome,
                        "fact": review.fact_after_save(book.expenses, ids, book.today)}
    orders, total = review.delivery_orders(book.expenses, book.today)
    tagged = review.tag(book.expenses)
    ordered = tagged[tagged.id.isin(ids)].group.isin(config.DELIVERY).any()
    if ordered and orders >= review.NUDGE_AT and not db.nudged_recently(
            "delivery", book.today, book.path):
        state.nudge = {"id": db.add_nudge("delivery", book.today, book.path),
                       "orders": orders, "total": total}
    state.month = max(r["spent_on"] for r in rows)[:7]
    state.pop("drafts", None)
    state.pop("undo", None)
    state.form = state.get("form", 0) + 1
    go("Entries")


def check(book: Book) -> None:
    """The user sees and corrects every entry before the book changes."""
    st.subheader("Check before you save")
    if state.heard:
        st.text(f"Heard: {state.heard}")
    if state.status == "none":
        st.info("I found no payment in that. Say the amount, or fill in the form.")
    elif state.status == "failed":
        st.warning("I could not read the reply. Fill in the form by hand, or try again.")
    rows, gaps = [], []
    many = len(state.drafts) > 1
    for i, draft in enumerate(state.drafts):
        key = f"d{state.batch}-{draft.setdefault('n', i)}-"
        # an open box keeps its place even while its title changes
        amount = ledger.rupees(draft["amount"]) if draft["amount"] else "amount missing"
        name = plain(draft["merchant"] or draft["category"] or "Transfer")
        with st.expander(f"**{name}** · {amount}", expanded=not many or not draft["amount"]
                         or bool(ledger.missing(draft, book.accounts)), key=f"{key}box"):
            row = entry_fields(book, draft, key)
            rows.append(row)
            gap = ledger.missing(row, book.accounts)
            gaps += gap
            if gap:
                st.warning(f"Missing: {', '.join(gap)}")
            elif draft.get("guessed") and row["account_id"] and book.accounts:
                st.caption(f"I chose {plain(book.account_names[row['account_id']])}, "
                           "because you did not say an account.")
            if many and st.button("Remove this entry", key=f"{key}drop"):
                state.drafts.pop(i)
                st.rerun()
    if st.button("Add another entry", icon=":material/add:", width="stretch"):
        top = max(d["n"] for d in state.drafts)
        state.drafts.append({**blank(book, state.drafts[0]["member"]), "n": top + 1})
        st.rerun()
    label = "Save" if len(rows) == 1 else f"Save {len(rows)} entries"
    if st.button(label, type="primary", width="stretch"):
        if gaps:
            st.error(f"Fill in: {', '.join(dict.fromkeys(gaps))}.")
        else:
            save(book, rows, state.source)
    if st.button("Cancel", width="stretch"):
        del state.drafts
        state.form = state.get("form", 0) + 1
        st.rerun()


def use_example(sentence: str) -> None:
    """Runs before the page is drawn, so it can still fill the field. It calls no one."""
    if state.get(f"audio{state.form}"):
        state.form += 1                  # a recording would win over the tapped sentence
    state[f"typed{state.form}"] = sentence


def examples(book: Book) -> None:
    if book.is_demo:
        st.html(EXAMPLES_CSS)
        with st.container(key="examples", horizontal=True):
            for i, sentence in enumerate(demo.SAY):
                st.button(sentence, key=f"example{i}", on_click=use_example, args=(sentence,))
    elif book.entries.empty:
        st.caption(f"For example: “{demo.SAY[0]}”")


def screen(book: Book) -> None:
    part = "check" if "drafts" in state else "ask" if "ask" in state else "talk"
    with place(("talk", "check", "ask"), part):
        {"talk": talk, "check": check, "ask": ask.screen}[part](book)


def talk(book: Book) -> None:
    form = state.setdefault("form", 0)
    ask.wishes(book)
    if review.missed_days(book.expenses, book.quiet, book.today):
        st.info("Welcome back. Tell me what you remember. A rough amount is okay.")
    st.html(PROMISE)
    who = book.members[0]
    if len(book.members) > 1:
        who = st.segmented_control("Who is speaking?", book.members, default=who,
                                   format_func=plain, key=f"who{'|'.join(book.members)}") or who
    audio = st.audio_input("Tell me what you spent, or ask before you buy.", sample_rate=16000,
                           key=f"audio{form}")
    examples(book)
    typed = st.text_input("Or type it", placeholder="shoes 1999, vaangalama?",
                          key=f"typed{form}")
    context = {"categories": [*book.categories("expense"), *config.INCOME],
               "accounts": [a["name"] for a in book.accounts], "members": book.members}
    if st.button("Tell Khazanchi", type="primary", width="stretch"):
        heard, source = typed.strip(), "text"
        if audio:
            data, source = audio.getvalue(), "voice"
            key = hashlib.sha256(data).hexdigest()      # one recording is paid for once
            if key not in state:
                if text := sarvam_call(sarvam.transcribe, data, book=book):
                    state[key] = text
            heard = state.get(key, "")
        if heard:
            result = sarvam_call(sarvam.parse_expenses, heard, book.today, book=book, **context)
            if result and result.intent != "log":
                ask.start(book, result, heard, who)
            start_check(book, result, heard, source, who)
        elif not audio:
            st.warning("Speak or type an expense first.")
    deals.teaser(book)
    open_day = book.today.isoformat() not in review.logged(book.expenses, book.quiet)
    with st.container(key="line-other"):
        columns = st.columns(2 if open_day else 1)
        if columns[0].button("Fill in by hand", width="stretch"):
            start_check(book, sarvam.ParseResult([], "ok"), "", "text", who)
        if open_day and columns[1].button("No spend today", width="stretch"):
            db.add_quiet_day(book.today, who, book.path)
            st.rerun()

    with st.expander("Add a bill photo"):
        photo = st.file_uploader("Photo of one bill", type=["jpg", "jpeg", "png"],
                                 key=f"bill{form}")
        if photo and st.button("Read this bill"):
            result = sarvam_call(sarvam.read_bill, photo.getvalue(), photo.type, book.today,
                                 book=book)
            start_check(book, result, "", "bill", who)

    question.card(book)              # below the microphone, which always comes first
    ticket(book)
    if book.now >= daily.EVENING:
        from ui.review import voice_button
        text, tamil = daily.line(book.expenses, book.quiet, book.today)
        with st.container(key="pane-evening"):
            st.write(plain(text))
            voice_button("Hear it in Tamil", tamil, "hear_evening", book)
    bills = ledger.upcoming(db.recurring(book.path), book.today)
    if bills:
        st.html(f'<div class="split" style="align-items:baseline"><h3 style="margin:0">Coming up</h3>'
                f'<small>{ledger.rupees(sum(b["amount"] for b in bills))} planned</small></div>'
                + parts.calendar_cards(bills))
    if not book.expenses.empty and not (book.profile or {}).get("goal"):
        with st.container(key="pane-goal"):
            st.write("Good start. Now choose one goal. It takes one minute.")
            if st.button("Choose one goal", width="stretch"):
                go("More")
    if book.is_demo and st.button("See live scenarios", icon=":material/bolt:", width="stretch"):
        state.live = True
        st.rerun()


def ticket(book: Book) -> None:
    """This week on one ticket. Tap a day to see it."""
    monday = review.monday_of(book.today)
    week = [monday + timedelta(days=i) for i in range(7)]
    logged = review.logged(book.expenses, book.quiet)
    days = review.days_logged(book.expenses, book.quiet, monday)
    with st.container(key="pane-ticket"):
        day = st.segmented_control(
            "Day", week, default=book.today, key="week", label_visibility="collapsed",
            format_func=lambda d: parts.day_label(d, book.today, logged)) or book.today
        rows = book.expenses[book.expenses.spent_on == day.isoformat()]
        name = "Today" if day == book.today else f"{day:%A}"
        if day > book.today:
            note = "This day is still to come."
        elif not rows.empty:
            note = f"{len(rows)} {'expense' if len(rows) == 1 else 'expenses'}"
        else:
            note = "No spend" if day.isoformat() in logged else "Nothing logged"
        st.html(f'<div class="tear"></div><div class="split"><div><small>{name}, {day:%d %b}</small>'
                f'{parts.amount(rows.amount.sum(), "mid")}<small>{note}</small></div>'
                f'<div style="text-align:end"><div class="mid">{days} of 7 days</div>'
                "<small>Four make a good week</small></div></div>")
