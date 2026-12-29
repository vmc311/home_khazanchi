"""Speak or type, then check. Saving opens the entries page."""
import hashlib
from datetime import date

import streamlit as st

import config
from core import lang, db, demo, ledger, review, sarvam
from ui import ask, history, insight, parts, signals
from ui.common import Book, entry_fields, go, just_spoken, place, plain, sarvam_call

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
# the server hears of a recording only when it ends, so the browser hides the examples at the start
SPEAKING_CSS = """<style>
/* they stay hidden for a few seconds after it, until the server has taken them away */
.st-key-examples,.st-key-prompts [data-testid=stCaptionContainer]{transition:visibility 0s 5s}
.stApp:has([data-testid=stAudioInput] [aria-label="Stop recording"]) :is(.st-key-examples,.st-key-prompts [data-testid=stCaptionContainer]){visibility:hidden;transition:none}
</style>"""
# second actions look like words, not like more boxes, but a finger still finds them
QUIET_CSS = """<style>
.st-key-ways [data-testid=stExpander] details{background:none;border-color:var(--line)!important;box-shadow:none}
.st-key-quiet{justify-content:space-between;gap:0 12px!important;margin-block-start:-8px}
.st-key-quiet>*{flex:none!important;inline-size:auto!important}
.st-key-quiet button{min-block-size:48px;padding-inline:4px;color:var(--ink)}
.st-key-quiet button p{font-size:.9375rem;font-weight:600;white-space:nowrap}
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


# a heading pulls the next part up, and here that part is a card
CHECK_CSS = "<style>.st-key-part-check .stHeading{margin-block-end:12px}</style>"


def day_word(day: str, today: date) -> str:
    spent = date.fromisoformat(day)
    return {0: "Today", 1: "Yesterday"}.get((today - spent).days, f"{spent:%d %b}")


def summary(book: Book, rows: list[dict]) -> str:
    """What the app understood, with every change that the family made below."""
    out = []
    for r in rows:
        kind = r["category"] or "Transfer"
        name = r["merchant"] or kind
        small = [kind if name != kind else "", "Income" if r["kind"] == "income" else "",
                 day_word(r["spent_on"], book.today)]
        out.append((config.ICONS.get(r["category"] or "transfer", config.PLAIN_ICON), name,
                    " · ".join(filter(None, small)), r["amount"]))
    return signals.got(out)


def changed(rows: list[dict], drafts: list[dict]) -> bool:
    return any((row.get(k) or None) != (draft.get(k) or None) for row, draft in zip(rows, drafts)
               for k in ("kind", "amount", "category", "merchant", "member", "account_id",
                         "to_account_id", "to_member", "spent_on", "note"))


def save_button(book: Book, rows: list[dict], gaps: list[str], label: str, warn: bool) -> None:
    """warn: say what is missing before a tap too."""
    tapped = st.button(label, type="primary", width="stretch")
    if gaps:
        if tapped or warn:
            (st.error if tapped else st.warning)(f"Fill in: {', '.join(dict.fromkeys(gaps))}.")
    elif tapped:
        save(book, rows, state.source)


def edit_boxes(book: Book) -> tuple[list[dict], list[str]]:
    """One box for each entry. Returns the entries as they are now, and what they still need."""
    rows, gaps = [], []
    many = len(state.drafts) > 1
    for i, draft in enumerate(state.drafts):
        key = f"d{state.batch}-{draft.setdefault('n', i)}-"
        # an open box keeps its place even while its title changes
        amount = ledger.rupees(draft["amount"]) if draft["amount"] else "amount missing"
        name = plain(draft["merchant"] or draft["category"] or "Transfer")
        with st.expander(f"**{name}** · {amount}", key=f"{key}box",
                         expanded=bool(ledger.missing(draft, book.accounts))):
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
    return rows, gaps


def check(book: Book) -> None:
    """The user sees and corrects every entry before the book changes."""
    st.html(CHECK_CSS)
    st.subheader("Check before you save")
    understood = any(d["amount"] for d in state.drafts)       # else the family fills in a form
    if state.heard and not understood:
        st.text(f"Heard: {state.heard}")
    if state.status == "none":
        st.info("I found no payment in that. Say the amount, or fill in the form.")
    elif state.status == "failed":
        st.warning("I could not read the reply. Fill in the form by hand, or try again.")
    top = st.container(key="check-top")         # filled after the boxes, so it shows each change
    if understood:
        st.html('<h3 style="margin:0">Change something</h3>'
                "<small>Optional. Open an entry to correct it.</small>")
    rows, gaps = edit_boxes(book)
    label = "Save" if len(rows) == 1 else f"Save {len(rows)} entries"
    if understood:
        with top:
            with st.container(key="pane-got"):
                if state.heard:
                    st.html(signals.ai("I heard") + signals.heard(state.heard, state.drafts))
                st.html(summary(book, rows))
            save_button(book, rows, gaps, label, warn=True)
    if st.button("Add another entry", icon=":material/add:", width="stretch"):
        number = max(d["n"] for d in state.drafts)
        state.drafts.append({**blank(book, state.drafts[0]["member"]), "n": number + 1})
        st.rerun()
    if not understood:
        save_button(book, rows, gaps, label, warn=False)
    elif changed(rows, state.drafts):           # the first button is far above by now
        save_button(book, rows, gaps, "Save with my changes", warn=False)
    if st.button("Cancel", width="stretch"):
        del state.drafts
        state.form = state.get("form", 0) + 1
        st.rerun()


def use_example(sentence: str) -> None:
    """Runs before the page is drawn, so it can still fill the field. It calls no one."""
    if state.get(f"audio{state.form}"):
        state.form += 1                  # a recording would win over the tapped sentence
    state[f"typed{state.form}"] = sentence


def examples(book: Book, audio) -> None:
    """What to say, until the first recording. After that the family knows."""
    if audio:
        state.spoke = True
    if state.get("spoke"):
        return
    st.html(SPEAKING_CSS)
    if book.is_demo:
        st.html(EXAMPLES_CSS)
        with st.container(key="examples", horizontal=True):
            for i, sentence in enumerate(demo.SAY):
                st.button(sentence, key=f"example{i}", on_click=use_example, args=(sentence,))
    elif book.entries.empty:
        st.caption(f"For example: “{demo.SAY[0]}”")


def screen(book: Book) -> None:
    part = ("check" if "drafts" in state else "ask" if "ask" in state
            else "history" if "history" in state else "talk")
    with place(("talk", "check", "ask", "history"), part):
        {"talk": talk, "check": check, "ask": ask.screen, "history": history.screen}[part](book)


def talk(book: Book) -> None:
    form = state.setdefault("form", 0)
    if st.button("Can we buy it?", width="stretch", key="ai-buy", icon=":material/auto_awesome:"):
        go("Ask")
    ask.wishes(book)
    if review.missed_days(book.expenses, book.quiet, book.today):
        st.info("Welcome back. Tell me what you remember. A rough amount is okay.")
    who = book.members[0]
    if len(book.members) > 1:
        who = st.segmented_control("Who is speaking?", book.members, default=who,
                                   format_func=plain, key=f"who{'|'.join(book.members)}") or who
    voice = st.container(border=True)
    voice.subheader("Voice")
    mine = book.expenses[book.expenses.spent_on == book.today.isoformat()]
    voice.caption(f"Today so far: {ledger.rupees(mine.amount.sum())} in {len(mine)} spends. Tap the coin, speak, and tap it again.")
    with voice:
        audio = st.audio_input("Voice", sample_rate=16000, key=f"audio{form}",
                               label_visibility="collapsed")
    spoken = just_spoken(audio, "talk")
    prompts = st.container(key="prompts")   # always here, so nothing below it moves
    with prompts:
        examples(book, audio)
    text = st.container(border=True)
    text.subheader("Text")
    typed = text.text_input("Text", placeholder="Type here", key=f"typed{form}",
                            label_visibility="collapsed")
    context = {"categories": [*book.categories("expense"), *config.INCOME],
               "accounts": [a["name"] for a in book.accounts], "members": book.members}
    if text.button("Tell Khazanchi", type="primary", width="stretch", key="ai-tell",
                   icon=":material/auto_awesome:") or spoken:
        with prompts:                       # the wait shows under the coin, where the eye is
            tell(book, audio if spoken or not typed.strip() else None, typed.strip(), context, who)
    history.button(book, who)
    insight.card(book)
    st.html(QUIET_CSS)
    with st.container(key="ways"), st.expander("Other ways to add"):
        other_ways(book, who, form)
    open_day = book.today.isoformat() not in review.logged(book.expenses, book.quiet)
    if not open_day and not book.is_demo:
        return
    with st.container(key="quiet", horizontal=True):
        if open_day and st.button("No spend today", type="tertiary"):
            db.add_quiet_day(book.today, who, book.path)
            st.rerun()
        if book.is_demo and st.button("See live scenarios", icon=":material/bolt:",
                                      type="tertiary"):
            state.live = True
            st.rerun()


def tell(book: Book, audio, typed: str, context: dict, who: str) -> None:
    """Read one recording or one typed line, then open the check screen."""
    heard, source = typed, "text"
    lang.typed(typed)
    if audio:
        data, source = audio.getvalue(), "voice"
        key = hashlib.sha256(data).hexdigest()          # one recording is paid for once
        if key not in state:
            if text := sarvam_call(sarvam.transcribe, data, book=book):
                state[key] = text
        heard = state.get(key, "")
    if heard:
        result = sarvam_call(sarvam.parse_expenses, heard, book.today, book=book, **context)
        if result and result.intent != "log":
            ask.start(book, result, heard, who)
        start_check(book, result, heard, source, who)
    elif audio:
        st.warning("I heard no words. Tap the coin and speak again, or type it.")
    else:
        st.warning("Speak or type an expense first.")


def other_ways(book: Book, who: str, form: int) -> None:
    """The ways to log one entry without a sentence."""
    if st.button("Fill in by hand", width="stretch"):
        start_check(book, sarvam.ParseResult([], "ok"), "", "text", who)
    photo = st.file_uploader("Photo of one bill", type=["jpg", "jpeg", "png"], key=f"bill{form}")
    if photo and st.button("Read this bill", width="stretch"):
        result = sarvam_call(sarvam.read_bill, photo.getvalue(), photo.type, book.today, book=book)
        start_check(book, result, "", "bill", who)
