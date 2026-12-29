"""What we own and owe: by voice or by hand, exact or as a range."""
import hashlib
from datetime import date

import streamlit as st

from core import db, ledger, sarvam, savings, lang
from ui import draw_savings, parts
from ui.common import Book, just_spoken, plain, sarvam_call

state = st.session_state
ICONS = {"Fixed deposit": "🏦", "Recurring deposit": "🏦", "PF or PPF": "🏛️", "Gold": "🪙",
         "Mutual funds": "🌱", "Shares": "📈", "Chit fund": "🤝", "Property": "🏠",
         "Money lent": "🤝", "Home loan": "🏠", "Vehicle loan": "🛵", "Gold loan": "🪙",
         "Education loan": "🎒"}
SIDE_ICONS = {"own": "💰", "owe": "📄", "cover": "☂️"}
AMOUNT = {"own": "Value now", "owe": "Still to pay", "cover": "Cover amount"}
DATE = {"own": "It matures on", "owe": "It ends on", "cover": "Renew before"}


def fields(book: Book, h: dict, key: str) -> dict:
    """The fields of one thing. The family chooses exact or range for each one."""
    kind = st.selectbox("What is it?", savings.ALL_KINDS, savings.ALL_KINDS.index(h["kind"]),
                        key=f"{key}kind")
    side = savings.SIDE_OF[kind]
    out = {**h, "kind": kind}
    out["name"] = savings.clean_name(st.text_input(
        "Name", h.get("name") or "", max_chars=40, key=f"{key}name",
        help="A nickname. Do not write an account or policy number."))
    ranged = h.get("low") is not None and h["low"] != h["high"]
    how = st.segmented_control("Amount as", ["Exact", "Range"], key=f"{key}how",
                               default="Range" if ranged else "Exact") or "Exact"
    if how == "Exact":
        now = None if ranged else h.get("high")
        value = st.number_input(f"{AMOUNT[side]} (₹)", 0.0, float(savings.MOST),
                                float(now) if now else None, step=1000.0, format="%.0f",
                                placeholder="How much?", key=f"{key}amount")
        out["low"] = out["high"] = value or None
    else:
        now = (h.get("low"), h.get("high"))
        options = savings.RANGES if now in savings.RANGES or not ranged else [now, *savings.RANGES]
        pick = st.selectbox(AMOUNT[side], options, options.index(now) if now in options else None,
                            format_func=lambda r: savings.range_text(*r), key=f"{key}range",
                            placeholder="Choose a range")
        out["low"], out["high"] = pick or (None, None)
    label = {"own": "You add each month (₹)", "owe": "EMI each month (₹)",
             "cover": "Premium each month (₹)"}[side]
    out["monthly"] = st.number_input(label, 0.0, 9_999_999.0, h.get("monthly"), step=500.0,
                                     format="%.0f", key=f"{key}monthly", placeholder="Optional")
    out["monthly"] = out["monthly"] or None
    people = [*book.members, "Joint"]
    if h.get("holder") and h["holder"] not in people:
        people.append(h["holder"])
    out["holder"] = st.selectbox("Whose is it?", people,
                                 people.index(h["holder"]) if h.get("holder") else len(book.members),
                                 key=f"{key}who")
    day = st.date_input(DATE[side], date.fromisoformat(h["ends_on"]) if h.get("ends_on") else None,
                        min_value=date(2000, 1, 1), max_value=date(2100, 12, 31),
                        key=f"{key}date", format="DD/MM/YYYY")
    out["ends_on"] = day.isoformat() if day else None
    out["said_on"] = book.today.isoformat()
    return out


@st.dialog("Savings and loans")
def edit(book: Book, h: dict | None = None) -> None:
    key = f"h{h['id'] if h else 'new'}-{state.get('edits', 0)}-"
    out = fields(book, h or {"kind": "Fixed deposit"}, key)
    if st.button("Save", type="primary", width="stretch", key=f"{key}save"):
        if not out["high"]:
            st.error("Fill in the amount, or choose a range.")
            return
        db.save_holding(out, book.path)
        state.edits = state.get("edits", 0) + 1
        st.rerun()
    if h and st.button("Delete", width="stretch", key=f"{key}delete"):
        db.delete_holding(h["id"], book.path)
        state.edits = state.get("edits", 0) + 1
        state.flash = "Deleted."
        st.rerun()


def check(book: Book) -> None:
    """The family sees and corrects every line before the book changes."""
    st.subheader("Check before you save")
    st.text(f"Heard: {state.found_note}")
    out = []
    many = len(state.found) > 1
    for h in state.found:
        key = f"f{state.found_batch}-{h['n']}-"
        amount = ledger.rupees(h["high"]) if h["high"] else "amount missing"
        with st.expander(f"**{plain(h['kind'])}** · {plain(amount)}",
                         expanded=not many or not h["high"], key=f"{key}box"):
            got = fields(book, h, key)
            out.append(got)
            if not got["high"]:
                st.warning("Missing: the amount. You can choose a range.")
            if many and st.button("Remove this line", key=f"{key}drop"):
                state.found = [x for x in state.found if x["n"] != h["n"]]
                st.rerun()
    if st.button("Save" if len(out) == 1 else f"Save {len(out)} lines", type="primary",
                 width="stretch"):
        if any(not h["high"] for h in out):
            st.error("Fill in each amount, or choose a range.")
        else:
            for h in out:
                db.save_holding(h, book.path)
            state.flash = "Saved."
            close()
    if st.button("Cancel", width="stretch"):
        close()


def close() -> None:
    state.pop("found", None)
    state.wealth_form = state.get("wealth_form", 0) + 1
    st.rerun()


def add(book: Book) -> None:
    form = state.setdefault("wealth_form", 0)
    st.subheader("Add what you own or owe")
    audio = st.audio_input("Tap the coin and say it. A rough amount is okay.", sample_rate=16000,
                           key=f"wealth-audio{form}")
    typed = st.text_input("Or type it", key=f"wealth-typed{form}",
                          placeholder="FD 2 latcham, gold loan 50000 baaki")
    spoken = just_spoken(audio, "wealth")
    if st.button("Tell Khazanchi", type="primary", width="stretch") or spoken:
        heard = typed.strip()
        if audio and (spoken or not heard):
            data = audio.getvalue()
            key = hashlib.sha256(data).hexdigest()       # one recording is paid for once
            if key not in state:
                if text := sarvam_call(sarvam.transcribe, data, book=book):
                    state[key] = text
            heard = state.get(key, "")
        if heard:
            talk = sarvam_call(savings.parse_savings, heard, book=book)
            if talk and talk.items:
                state.found = [{"n": i, "kind": x["kind"], "name": x["name"], "low": x["amount"],
                                "high": x["amount"], "monthly": x["monthly"]}
                               for i, x in enumerate(talk.items)]
                state.found_note = heard
                state.found_batch = state.get("found_batch", 0) + 1
                st.rerun()
            elif talk:
                st.info("I found no savings or loan in that. Say it again, or fill in by hand.")
        elif not audio:
            st.warning("Speak or type first.")
    if st.button("Fill in by hand", width="stretch"):
        edit(book)


def rows(book: Book, holdings: list[dict]) -> None:
    for side, title in savings.SIDES.items():
        mine = [h for h in holdings if savings.SIDE_OF.get(h["kind"]) == side]
        if not mine:
            continue
        st.subheader(title)
        with st.container(key=f"pane-rows-{side}"):
            for h in mine:
                small = [h["kind"], h["holder"]]
                if h["monthly"]:
                    small.append(f"{ledger.rupees(h['monthly'])} each month")
                if h["ends_on"]:
                    small.append(f"{date.fromisoformat(h['ends_on']):%d %b %Y}")
                if st.button(f"**{plain(h['name'] or h['kind'])}** "
                             f"*{plain(savings.range_text(h['low'], h['high']))}* "
                             f":small[{plain(' · '.join(small))}]", key=f"holding-{h['id']}",
                             icon=ICONS.get(h["kind"], SIDE_ICONS[side]), width="stretch"):
                    edit(book, h)


def picture_of(book: Book, holdings: list[dict]) -> savings.Picture:
    return savings.picture(holdings, book.accounts, ledger.balances(book.entries, book.accounts))


def headline(pic: savings.Picture) -> tuple[str, tuple[float, float]]:
    """What is left needs both sides. With one side only, show that side."""
    if not pic.owe[1]:
        return "We own", pic.own
    if not pic.own[1]:
        return "We owe", pic.owe
    return "What stays after all loans", pic.left


def screen(book: Book) -> None:
    from ui.review import voice_button
    if state.get("found"):
        check(book)
        return
    holdings = db.holdings(book.path)
    pic = picture_of(book, holdings)
    known = bool(pic.parts or pic.owe[1])
    if known:
        st.subheader("What we own and owe")
        with st.container(key="pane-wealth"):
            label, (low, high) = headline(pic)
            big = (parts.amount(low) if low == high else
                   f'<div class="mid">{draw_savings.between(low, high)}</div>')
            st.html(f'<small>{label}</small>{big}<div style="padding-block-start:14px">'
                    f"{draw_savings.own_and_owe(pic)}</div>"
                    + parts.points(savings.facts(
                        pic, holdings, savings.needs_each_month(book.expenses, book.today),
                        book.today)))
            voice_button(f"Hear it in {lang.name()}", savings.script(pic), "hear_wealth", book)
        if pic.parts:
            st.subheader("Where it is")
            with st.container(key="pane-where"):
                st.html(draw_savings.places(pic.parts))
                st.caption("Bank, cash and card amounts come from your accounts in Entries.")
    else:
        st.info("Add one thing, such as a fixed deposit. A range is enough. "
                "Your bank balances come from Entries, so do not add them here.")
        add(book)
    rows(book, holdings)
    if known:
        add(book)                           # the picture comes first, then adding to it
    st.caption("The app shows facts. It does not say where to invest or which loan to take.")
