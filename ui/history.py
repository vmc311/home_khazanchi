"""Add a day of UPI payments from screenshots. The family explains only the unclear ones."""
import hashlib
from pathlib import Path

import streamlit as st

import config
from core import history, sarvam
from core.ledger import rupees
from ui.common import Book, just_spoken, plain, sarvam_call

state = st.session_state
SAMPLE = Path(__file__).parent.parent / "assets" / "sample-upi.png"
MOST = 5
CSS = """<style>
[class*="st-key-pane-history"]{gap:0!important;padding:8px 18px!important}
.st-key-pane-history-ask{padding-block:16px!important}
[class*="st-key-tick-"],[class*="st-key-tick-"] .stCheckbox,[class*="st-key-tick-"] label{inline-size:100%!important}
[class*="st-key-tick-"] label{min-block-size:56px;padding-block:8px;align-items:center;margin:0}
[class*="st-key-tick-"] label>div:last-child{flex:1;min-inline-size:0}
[class*="st-key-tick-"] [data-testid=stMarkdownContainer]{flex:1;min-inline-size:0}
[class*="st-key-tick-"] svg polyline{stroke:var(--on-button)}
[class*="st-key-tick-"] p{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;line-height:1.35;color:var(--ink)}
[class*="st-key-tick-"] p strong{font-weight:650;overflow-wrap:anywhere}
[class*="st-key-tick-"] p em{font-style:normal;font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap}
[class*="st-key-tick-"] p small,[class*="st-key-tick-"] p>span{grid-column:1/-1;font-size:.9375rem!important;font-weight:500;color:var(--muted)}
.st-key-pane-history-ask .stHeading{margin-block-end:8px}
.st-key-pane-history-ask [class*="st-key-tick-"]+[class*="st-key-tick-"],.st-key-pane-history-rows>*+*{border-block-start:1px solid var(--line)}
.st-key-pane-history-ask [data-testid=stAudioInput]{margin-block-start:12px}
.st-key-pane-history-ask .stExpander{margin-block-start:4px}
.st-key-pane-history-ask .stExpander details{border:0!important;box-shadow:none;padding:0;background:none}
.st-key-pane-history-ask .stExpander summary{padding-inline:4px;min-block-size:48px}
.st-key-pane-history-ask [data-testid=stExpanderDetails]{padding-inline:0}
.st-key-pane-history-ask [data-testid=stAudioInput]>div{box-shadow:none!important;border-color:var(--line)!important}
.st-key-pane-history-ask .stTextInput{margin-block:12px}
.st-key-history-save button:disabled{opacity:.45}
/* the save button stays above the tab bar, so a long list needs no scroll */
[data-testid=stLayoutWrapper]:has(>.st-key-history-save){position:sticky;z-index:100;
  inset-block-end:calc(92px + env(safe-area-inset-bottom))}
</style>"""


def button(book: Book, who: str) -> None:
    """The way in, on the Talk page."""
    if st.button("Add from a UPI screenshot", icon=":material/add_photo_alternate:",
                 width="stretch"):
        state.history = {"path": book.path, "who": who, "texts": {}}
        st.rerun()


def close() -> None:
    state.pop("history", None)
    st.rerun()


def screen(book: Book) -> None:
    if state.history["path"] != book.path:      # it belongs to the book that was open before
        close()
    st.html(CSS)
    if "rows" in state.history:
        result(book)
    else:
        upload(book)


# ---- first the pictures ----

def upload(book: Book) -> None:
    st.subheader("Add from a UPI screenshot")
    st.write("In your UPI app, open the payment history and take a screenshot.")
    files = st.file_uploader(f"Up to {MOST} screenshots", type=["png", "jpg", "jpeg"],
                             accept_multiple_files=True, key="history-files")
    st.caption("Sarvam reads the image, so crop anything you don't want to share. "
               "Nothing is saved until you confirm.")
    pages = [(f.getvalue(), f.type) for f in files]
    if st.button("Find my payments", type="primary", width="stretch"):
        if not pages:
            st.warning("Choose a screenshot first.")
        elif len(pages) > MOST:
            st.warning(f"Choose {MOST} screenshots or fewer.")
        else:
            read(book, pages)
    if book.is_demo and st.button("Use a sample screenshot", width="stretch"):
        read(book, [(SAMPLE.read_bytes(), "image/png")])
    if st.button("Cancel", type="tertiary", width="stretch"):
        close()


def read(book: Book, pages: list[tuple[bytes, str]]) -> None:
    """Read every picture, then open the list. If nothing is found, say what else works."""
    found, bad = [], 0
    for photo, mime in pages:
        page = read_page(book, photo, mime)
        if page is None or page.status == "failed":
            bad += 1
        else:
            found.append(page)
    all_found = history.merge(found)
    if not all_found.rows:
        st.warning("I found no payment you made in that." if found else
                   "I could not read that. Try a clearer screenshot.")
        st.caption("You can also cancel, and say or type the payments on the Talk page.")
        return
    history.mark_known(all_found.rows, book.expenses)
    for i, row in enumerate(all_found.rows):
        row.update(n=i, on=not row["known"])
    state.history_batch = state.get("history_batch", 0) + 1
    state.history.update(rows=all_found.rows, left=all_found.left, missed=all_found.missed,
                         bad=bad, turn=0)
    st.rerun()


def read_page(book: Book, photo: bytes, mime: str) -> history.Found | None:
    texts, key = state.history["texts"], hashlib.sha256(photo).hexdigest()
    if key not in texts:                        # one picture is paid for once
        text = sarvam_call(sarvam.photo_text, photo, mime, book=book)
        if not (text or "").strip():
            return None
        texts[key] = text
    return sarvam_call(history.parse_history, texts[key], book.today,
                       book.categories("expense"), book=book)


# ---- then one list ----

def many(count: int, word: str = "payment") -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def left_out(now: dict) -> str:
    """What is not in the list, in one line."""
    why = [x[0] for x in now["left"]]
    parts = [f"{why.count(k)} {word}" for k, word in
             ((history.RECEIVED, "received"), (history.FAILED, "not completed")) if k in why]
    out = [f"Left out: {', '.join(parts)}."] if parts else []
    if now["missed"]:
        out.append(f"{many(now['missed'], 'amount')} not clear. Compare with your app.")
    if now["bad"]:
        out.append(f"{many(now['bad'], 'screenshot')} could not be read.")
    return " ".join(out)


def tick(book: Book, row: dict) -> None:
    """One payment. The tick decides if it goes into the book."""
    from ui.log import day_word                 # ui.log opens this page, so not at the top
    icon = config.ICONS.get(row["category"], config.PLAIN_ICON)
    day = day_word(row["spent_on"], book.today) if row["dated"] else "No date, so today"
    if row["known"]:
        small = f"{day} · Already in your book"
    elif row["unclear"] and row["category"] == "Other":
        small = day
    else:
        small = " · ".join(filter(None, (day, plain(row["note"] or row["category"]))))
    label = (f"**{icon} {plain(row['merchant'] or 'No name')}** *{rupees(row['amount'])}* "
             f":small[{small}]")
    row["on"] = st.checkbox(label, row["on"], key=f"tick-{state.history_batch}-{row['n']}")


def result(book: Book) -> None:
    now = state.history
    rows = now["rows"]
    total = sum(r["amount"] for r in rows)
    st.subheader(f"Found {many(len(rows))}, {rupees(total)}")
    if line := left_out(now):
        st.caption(line)
    unclear = [r for r in rows if r["unclear"] and not r["known"]]
    clear = [r for r in rows if r not in unclear]
    said = explain(book, unclear) if unclear else ""
    if clear:
        with st.container(key="pane-history-rows"):
            for row in clear:
                tick(book, row)
    chosen = [r for r in rows if r["on"]]
    with st.container(key="history-save"):
        tapped = st.button(f"Save {many(len(chosen))}" if chosen else "Nothing to save",
                           type="primary", width="stretch", disabled=not chosen)
    if tapped and said:                         # do not lose an answer that was not read yet
        understand(book, unclear, said)
    elif tapped:
        save(book, chosen)
    if st.button("Cancel", type="tertiary", width="stretch"):
        close()


def save(book: Book, chosen: list[dict]) -> None:
    from ui import log
    keep = ("merchant", "amount", "category", "spent_on", "note")
    rows = [{**log.blank(book, state.history["who"]), **{k: r[k] for k in keep}} for r in chosen]
    del state.history
    log.save(book, rows, "upi")


# ---- one answer for all unclear payments ----

def explain(book: Book, rows: list[dict]):
    """The payments that only the family can explain. Returns an answer that is still unread."""
    now = state.history
    key = f"history-{state.history_batch}-{now['turn']}-"
    options = book.categories("expense")
    with st.container(key="pane-history-ask"):
        st.subheader("What were these for?" if len(rows) > 1 else "What was this for?")
        for row in rows:
            tick(book, row)
        name = rows[0]["merchant"].split(" ")[0] or "The first one"
        audio = st.audio_input("Tell me all of them in one go" if len(rows) > 1 else "Tell me", sample_rate=16000,
                               key=f"{key}audio")
        typed = st.text_input("Or type it", placeholder=f"{name} was vegetables", max_chars=500,
                              label_visibility="collapsed", key=f"{key}typed").strip()
        spoken = just_spoken(audio, "history")
        said = audio.getvalue() if audio and (spoken or not typed) else typed
        if st.button("Use my answer", width="stretch") or spoken:
            if said:
                understand(book, rows, said)
            else:
                st.warning("Speak or type an answer first.")
        if note := now.pop("note", ""):
            st.info(note)
        with st.expander("Or choose a category", key=f"history-choose-{state.history_batch}"):
            for row in rows:
                st.selectbox(plain(row["merchant"] or "No name"), options,
                             None if row["category"] == "Other" else
                             options.index(row["category"]), placeholder="Other",
                             key=f"{key}{row['n']}", on_change=choose,
                             args=(row, f"{key}{row['n']}"))
    return said


def choose(row: dict, key: str) -> None:
    """Runs before the page is drawn, so the line above the choice shows it at once."""
    row.update(category=state[key] or "Other", note="")


def understand(book: Book, rows: list[dict], said) -> None:
    """Read one answer. The family sees the result before anything is saved."""
    words = sarvam_call(sarvam.transcribe, said, book=book) if isinstance(said, bytes) else said
    if words is None:
        return                                  # sarvam_call has shown why
    answers = sarvam_call(history.parse_answers, words, rows, book.categories("expense"),
                          book=book) if words.strip() else {}
    if not answers:
        st.warning("I could not match that to a payment. Say the name again, "
                   "or choose a category in the list.")
        return
    for i, answer in answers.items():
        rows[i].update(answer)
    state.history["turn"] += 1                  # new fields, so the choices show the answer
    state.history["note"] = (f"Filled in {len(answers)} of {len(rows)}. Check, then save.")
    st.rerun()
