"""The app must feel quick: no leftovers from another page, little repeated work, and signs of life."""
import random
from datetime import date, timedelta
from statistics import median

import pandas as pd

from core import demo, db, review
from tests.test_app import app, press, show, words  # noqa: F401

TODAY = date(2026, 12, 26)


def places(at):
    """The keys of the page containers that are on the screen now."""
    found = []

    def walk(block):
        for child in getattr(block, "children", {}).values():
            key = getattr(getattr(child, "proto", None), "id", "") or ""
            if "screen-" in str(key):
                found.append(str(key).split("screen-")[1])
            walk(child)
    walk(at.main)
    return found


def test_each_page_has_its_own_place(app):  # noqa: F811
    app.session_state["view"] = "Demo family"
    app.run()
    for page in ("Entries", "Review", "Goal", "Deals", "More", "Log"):
        assert places(show(app, page))[0] == page


def test_usual_is_the_same_as_the_slow_way():
    rng = random.Random(4)
    rows = [{"id": i, "spent_on": (TODAY - timedelta(days=rng.randrange(60))).isoformat(),
             "amount": rng.randrange(20, 900), "category": rng.choice(["Restaurants", "Rent", "Shopping"]),
             "merchant": rng.choice(["Swiggy", "Uber", "", "Blinkit"]), "note": ""}
            for i in range(150)]
    df = review.tag(pd.DataFrame(rows))
    monday = review.review_week(TODAY)
    for group in (None, *df.group.dropna().unique(), "Nothing"):
        totals = []
        for w in review._history(df, monday):
            week = review.in_week(df, w)
            week = week[week.group == group] if group else week[week.group.notna()]
            totals.append(float(week.amount.sum()))
        assert review._usual(df, monday, group) == float(median(totals))


def test_a_second_demo_is_the_same_book(tmp_path):
    first, second = str(tmp_path / "a.db"), str(tmp_path / "b.db")
    demo.build(first, TODAY)
    db.add_quiet_day(TODAY, "Asha", first)              # a visitor changes only their own copy
    demo.build(second, TODAY)
    assert db.quiet_days(second) == set() and len(db.load_entries(second)) > 50
    demo.build(first, TODAY)                            # "Start the demo again"
    assert db.quiet_days(first) == set()


def test_the_solved_examples_are_not_eval_cases():
    from core import sarvam
    from evals import cases
    shown = {m["content"] for m in sarvam.examples(TODAY, []) if m["role"] == "user"}
    scored = {sarvam.quoted(c[0]) for group in (cases.LOG, cases.INTENT, cases.ATTACK) for c in group}
    assert shown and not shown & scored
    from core import asker, home, savings
    assert not {t for t, _ in home.SOLVED} & {c[0] for c in cases.HOME}
    assert not {t for t, _ in savings.SOLVED} & {c[0] for c in cases.WEALTH}
    assert not {t for s in asker.SOLVED.values() for t, _ in s} & {c[1] for c in cases.REPLY}
    assert set(sarvam.NEEDED) < set(sarvam.schema([], [], [])["properties"]["expenses"]["items"]["properties"])


def test_a_sarvam_call_says_what_happens(monkeypatch):
    from contextlib import nullcontext

    from core import sarvam
    from ui import common
    said = []
    monkeypatch.setattr(common.st, "spinner", lambda text: said.append(text) or nullcontext())
    for work in (sarvam.transcribe, sarvam.parse_expenses, sarvam.speak, sarvam.word_answer):
        def fake():
            return "x"
        fake.__name__ = work.__name__
        assert common.sarvam_call(fake) == "x"
    assert len(set(said)) == 4 and all(said)


def test_entries_open_with_the_latest_days_and_show_the_rest(app, monkeypatch):  # noqa: F811
    rows = [{"spent_on": date(2026, 5, 1 + i // 2).isoformat(), "amount": 10, "category": "Other",
             "merchant": f"Shop {i}", "note": ""} for i in range(40)]
    db.add(rows, "text", "Me", app.session_state["open_path"])
    app.session_state["month"] = "2026-05"
    show(app, "Entries")

    def drawn():
        return [b for b in app.button if (b.key or "").startswith("row-")]
    assert len(drawn()) == 16                           # 15, and the rest of the last day
    press(app, "Show all 40 entries")
    assert len(drawn()) == 40 and "Show all" not in words(app)
