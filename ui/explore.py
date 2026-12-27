"""Explore: the family asks its own entries by voice, by text or with the filters."""
import hashlib
from dataclasses import replace
from datetime import date

import streamlit as st

import config
from core import explore, sarvam
from core.explore import FIELDS, Query
from core.ledger import rupees
from ui import draw_explore
from ui.common import Book, just_spoken, plain, sarvam_call

state = st.session_state
MOST_ENTRIES = 30
ONLY = "I can only answer from your entries. For example, ask:"


def screen(book: Book) -> None:
    now = state.get("explore")
    if not now or now["path"] != book.path:         # another book starts again
        now = state.explore = {"path": book.path, "query": Query(), "turn": 0, "said": "",
                               "notes": [], "asking": True, "refused": ""}
    st.html(draw_explore.CSS)
    if book.expenses.empty:
        st.info("The book has no expenses yet. Log a few on the Talk page, then ask about them.")
        return
    top, first, middle, last = (st.container() for _ in range(4))
    with top:
        if now["asking"]:
            ask(book, now)
        else:
            asked(now)
    with middle:                                    # read first, but drawn below a new answer
        query = filters(book, now)
    if query != now["query"]:                       # a tap on a filter needs no model
        now.update(query=query, notes=[], said="" if now["asking"] else now["said"])
        if now["refused"]:                          # the message above is old now
            now["refused"] = ""
            st.rerun()
    if now["refused"]:                              # an old answer would look like the reply
        return
    result = explore.ask_book(book.entries, query, book.today)
    with last if now["asking"] else first:
        answer(now, result)
    with last:
        details(result)


def asked(now: dict) -> None:
    with st.container(key="explore-more", horizontal=True, vertical_alignment="center"):
        st.caption(f"You asked: “{plain(now['said'])}”" if now["said"] else "Your own view")
        if st.button("Ask again", icon=":material/mic:"):
            now.update(asking=True, turn=now["turn"] + 1)
            st.rerun()


# ---- the question ----

def show(now: dict, query: Query, said: str, notes: list[str]) -> None:
    """A new query. New keys, so that the filters show what was understood."""
    now.update(query=query, said=said, notes=notes, asking=False, refused="",
               turn=now["turn"] + 1)


def sayings(book: Book) -> list[tuple[str, Query]]:
    """Questions that fit this book. Their queries are ready, so a tap calls nobody."""
    out = []
    recent = explore.review.tag(book.expenses)
    apps = recent[recent.group.isin(config.DELIVERY)]
    names = list(explore.shop_names(apps if len(apps) else book.expenses).values())
    if names:
        out.append((f"{names[0]} in the last 3 months?",
                    Query(split="month", shops=(names[0],))))
    out.append(("Which month was the costliest?", Query(split="month", period="all", rank="most")))
    if book.expenses.member.nunique() > 1:
        out.append(("Who spends more on groceries?",
                    Query(split="person", categories=("Groceries",), rank="most")))
    else:
        out.append(("What was the largest payment?", Query(measure="largest")))
    return out


def examples(book: Book, now: dict, key: str, count: int = 3) -> None:
    with st.container(key="explore-examples", horizontal=True):
        for i, (text, query) in enumerate(sayings(book)[:count]):
            st.button(plain(text), key=f"{key}example{i}", on_click=show,
                      args=(now, query, text, []))


def ask(book: Book, now: dict) -> None:
    key = f"explore-{now['turn']}-"
    audio = st.audio_input("Tap the coin and ask about your spending", sample_rate=16000,
                           key=f"{key}audio")
    spoken = just_spoken(audio, "explore")
    under = st.container()                          # the wait shows under the coin
    typed = st.text_input("Or type it", placeholder="Last month petrol evvalavu?", max_chars=300,
                          key=f"{key}typed").strip()
    tapped = st.button("Ask", type="primary", width="stretch", key=f"{key}ask")
    below = st.empty()                              # the old examples go before the wait starts
    if tapped or spoken:
        with under:
            send(book, now, audio if spoken or not typed else None, typed)
    if now["refused"] == "other":
        with below.container():
            st.info(ONLY)
            examples(book, now, key, 2)
    elif not audio and not typed and not now["said"]:
        with below.container():
            examples(book, now, key)


def send(book: Book, now: dict, audio, typed: str) -> None:
    """One recording or one typed line. A new recording comes here without a tap."""
    if not audio and not typed:
        st.warning("Speak or type a question first.")
        return
    now["refused"] = "unread"                       # until there is a query
    if words := heard(book, audio) if audio else typed:
        understand(book, now, words)


def heard(book: Book, audio) -> str:
    data = audio.getvalue()
    key = f"explore-heard-{hashlib.sha256(data).hexdigest()}"
    if key not in state:                            # one recording is paid for once
        text = sarvam_call(sarvam.transcribe, data, book=book)
        if text is None:
            return ""
        state[key] = text.strip()
    if not state[key]:
        st.warning("I heard no words. Speak again, or type it.")
    return state[key]


def understand(book: Book, now: dict, words: str) -> None:
    asked = sarvam_call(explore.parse_question, words, book.today, book.entries,
                        book.categories("expense"), book.members, book=book)
    if asked is None:                               # sarvam_call has shown why
        st.caption("The filters below work without Sarvam.")
    elif asked.status == "failed":
        st.warning("I could not read that question. Say it in another way, or use the filters.")
    elif asked.status == "other":
        now["refused"] = "other"
    else:
        show(now, asked.query, words, asked.notes)
        st.rerun()


# ---- the filters ----

def options(book: Book, field: str, chosen: tuple, kind: str) -> list[str]:
    rows = book.entries[book.entries.kind == kind]
    if field == "category":
        names = [c for c in book.categories(kind) if c in set(rows.category)]
    elif field == "group":
        names = explore.GROUPS
    elif field == "shop":
        names = explore.shop_names(rows).values()
    else:
        names = sorted({m or "Not set" for m in rows.member})
    return list(dict.fromkeys([*names, *chosen]))


def filters(book: Book, now: dict) -> Query:
    """The same query as controls. Returns what they say now."""
    q, key = now["query"], f"explore-{now['turn']}-"
    with st.container(key="explore-bar"):
        left, right, more = st.columns([1, 1, 0.4], gap="small", vertical_alignment="center")
        period = left.selectbox("Time", list(explore.PERIODS), list(explore.PERIODS).index(q.period),
                                format_func=explore.PERIODS.get, key=f"{key}period",
                                label_visibility="collapsed")
        split = right.selectbox("Split by", list(explore.SPLITS), list(explore.SPLITS).index(q.split),
                                format_func=explore.SPLITS.get, key=f"{key}split",
                                label_visibility="collapsed")
        with more.popover("Filter", icon=":material/tune:", key="explore-filter"):
            q = inside(book, q, key)
    first, last = q.first, q.last
    if period == "dates":
        start = date.fromisoformat(book.entries.spent_on.min())
        usual = explore.window(now["query"], book.today, start)
        days = st.date_input("From and to", (q.first or usual[0], q.last or usual[1]),
                             min_value=date(2000, 1, 1), max_value=book.today,
                             format="DD/MM/YYYY", key=f"{key}dates")
        if len(days) == 2:                          # one day is chosen, and the other comes next
            first, last = days
        elif not first:
            first, last = usual
    if words := understood(q):
        st.caption(plain(words))
    rank = q.rank if split == now["query"].split else ""
    return replace(q, period=period, split=split, first=first, last=last, rank=rank)


def inside(book: Book, q: Query, key: str) -> Query:
    kind = st.segmented_control("Money", ["expense", "income"], default=q.kind, key=f"{key}kind",
                                format_func={"expense": "Spent", "income": "Received"}.get) or q.kind
    with st.container(key="explore-inside"):
        places = [c for _ in range(3) for c in st.columns(2)]
    labels = (("category", "Category"), ("shop", "Shop" if kind == "expense" else "From"),
              ("person", "Person"), ("group", "Kind"))
    picked = {}
    for place, (field, label) in zip(places, labels):
        old = getattr(q, FIELDS[field]) if kind == q.kind else ()
        if field == "group" and kind == "income":
            continue
        picked[FIELDS[field]] = tuple(place.multiselect(
            label, options(book, field, old, kind), list(old), key=f"{key}{kind}{field}",
            placeholder="All"))
    items = tuple(st.multiselect("Mentions", list(q.items), list(q.items), key=f"{key}items",
                                 format_func=plain)) if q.items else ()
    measures = list(explore.MEASURES)
    measure = places[4].selectbox("Show", measures, measures.index(q.measure),
                                  format_func=explore.MEASURES.get, key=f"{key}measure")
    pairs = {"": "Nothing", "before": "Time before"} | {
        f: " and ".join(names) for f, name in FIELDS.items()
        if len(names := picked.get(name, ())) == 2}
    versus = places[5].selectbox("Compare", list(pairs), list(pairs).index(
        q.versus if q.versus in pairs else ""), format_func=pairs.get, key=f"{key}versus")
    return replace(q, kind=kind, measure=measure, versus=versus, items=items, **{"groups": (), **picked})


def understood(q: Query) -> str:
    """What the closed filter holds, in words."""
    words = [", ".join(getattr(q, name)) for name in FIELDS.values() if getattr(q, name)]
    if q.items:
        words.append(f"Mentions {', '.join(q.items)}")
    if q.kind == "income":
        words.insert(0, "Received")
    if q.measure != "total":
        words.append(explore.MEASURES[q.measure])
    if q.versus:
        words.append("Against the time before" if q.versus == "before" else "Side by side")
    return " · ".join(words)


# ---- the answer ----

def answer(now: dict, a: explore.Answer) -> None:
    for note in now["notes"]:
        st.caption(plain(note))
    with st.container(key="pane-explore"):
        st.html(draw_explore.sentence(a))
        if picture := draw_explore.chart(a, config.ICONS):
            st.html(picture)
        for note in a.notes:
            st.caption(plain(note))
        if a.facts:
            st.html(draw_explore.facts(a.facts))


def details(a: explore.Answer) -> None:
    if a.entries is None or a.entries.empty:
        return
    if draw_explore.needs_list(a):
        with st.expander("See the numbers"):
            st.html(draw_explore.numbers(a))
    count = len(a.entries)
    with st.expander(f"See the entries ({count})"):
        st.html(draw_explore.entries([line(r) for r in a.entries.head(MOST_ENTRIES).itertuples()]))
        if count > MOST_ENTRIES:
            st.caption(f"These are the newest {MOST_ENTRIES}. The Entries page has all of them.")


def line(r) -> tuple[str, str, str]:
    name = explore.named(r)
    small = [explore.day_text(r.day, True), r.category if r.category != name else "", r.person]
    return name, " · ".join(filter(None, small)), rupees(r.amount)
