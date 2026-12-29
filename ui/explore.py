"""The answer to a question about spending. The box for the question is in ui/khazanchi.py."""
import re
from dataclasses import replace
from datetime import date

import streamlit as st

import config
from core import explore, sarvam
from core.explore import FIELDS, Query
from core.ledger import rupees
from ui import draw_explore, signals
from ui.common import Book, plain, sarvam_call

state = st.session_state
MOST_ENTRIES = 30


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


# "can we buy it" in the ways that families say it; "what did we buy" is a question about the past
BUYING = re.compile(
    r"\b(?:can|could|should|shall|may) (?:we|i|you)\b(?!.*\b(?:loan|insurance|policy|funds?|invest\w*|shares?|stocks?)\b)"
    r".*(?:\b(?:buy|afford|get|purchase|order)\b|\b(?:take|have|bring|pick)\b.*\d)|\bafford\b|vaanga?l[ao]a?m|"
    r"vaanganum|\ble (?:sakt|le|lu|loon)|kharid\w* (?:sakt|le|lu|na)|வாங்கலாம|வாங்கணும|ले सकत|ले लें|"
    r"ख़?रीद\w* सकत|खरीदना|खरीद लें|\btago(?:l+a)?bahud|ತಗೋಬಹುದ|ತಗೊಳ್ಳಬಹುದ|ಖರೀದಿಸಬಹುದ|ಖರೀದಿ ಮಾಡಬಹುದ", re.IGNORECASE)
NO = {"advice": "I can show what you spent. I do not give investment or loan advice.",
      "forecast": "I can only answer about money that is in your book already."}


def read(book: Book, key: str, text: str) -> dict:
    """What the question asks for. Sarvam reads each question once."""
    name = f"{key}-asked"
    now = state.get(name)
    if now and (now["said"], now["path"]) == (text, book.path):
        return now
    now = {"said": text, "path": book.path, "status": "buy", "why": "", "query": Query(), "notes": []}
    if not BUYING.search(text):
        asked = sarvam_call(explore.parse_question, text, book.today, book.entries,
                            book.categories("expense"), book.members, book=book)
        now["status"] = asked.status if asked else "down"
        if asked:
            now.update(why=asked.why, query=asked.query, notes=asked.notes)
        if now["status"] == "other" and re.search(r"\d", text):      # "we can take a phone of 40000"
            thought = sarvam_call(sarvam.parse_expenses, text, book.today, book=book)
            if thought and thought.intent == "ask" and re.search(r"[^\W\d_]", thought.item):
                now["status"] = "buy"
    return keep(name, now)


def keep(name: str, now: dict) -> dict:
    """New keys for the filters, so that they show what was understood."""
    state["explore-turn"] = now["turn"] = state.get("explore-turn", 0) + 1
    state[name] = now
    return now


def reply(book: Book, key: str, text: str) -> str:
    """The answer below the box. Returns "buy" if the family asks about something to buy."""
    now = read(book, key, text)
    status = now["status"]
    if status == "buy":
        return status
    if status == "ok":
        first, middle, last = (st.container() for _ in range(3))
        with middle:                                # read first, but drawn below the answer
            query = filters(book, now)
        if query != now["query"]:                   # a tap on a filter needs no model
            now.update(query=query, notes=[])
        result = explore.ask_book(book.entries, query, book.today)
        with first:
            answer(now, result)
        with last:
            details(result)
        return status
    if status == "other":
        st.info(NO.get(now["why"], "I can only answer from your entries. Ask about a shop, a person or a month."))
        return status
    st.warning("I could not read that question. Say it in another way." if status == "failed"
               else "Sarvam did not answer.")
    if st.button("Try again", key=f"{key}-again"):
        state.pop(f"{key}-asked", None)
        st.rerun()
    return status


def pick(book: Book, key: str, text: str, query: Query) -> None:
    """A tapped example. Its query is ready, so it calls nobody."""
    state[f"{key}-text"] = text
    keep(f"{key}-asked", {"said": text, "path": book.path, "status": "ok", "why": "", "query": query,
                          "notes": []})


def examples(book: Book, key: str) -> None:
    with st.container(key="explore-examples", horizontal=True):
        for i, (text, query) in enumerate(sayings(book)):
            st.button(plain(text), key=f"{key}-example{i}", on_click=pick, args=(book, key, text, query))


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
    with st.container(key="pane-explore"):
        st.html(signals.ai("Khazanchi's answer"))
        for note in now["notes"]:
            st.caption(plain(note))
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
