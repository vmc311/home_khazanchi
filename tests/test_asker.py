"""One question a day: the gaps, the rules, the answers and the screens."""
from datetime import date, timedelta

import pytest

from core import asker, db, demo, review, sarvam
from core import facts as told
from test_app import app, book_path, press, show, words  # noqa: F401  (app is a fixture)

TODAY = date(2026, 12, 26)          # a Saturday
MON = date(2026, 12, 14)            # Monday of the last finished week


def ago(n):
    return TODAY - timedelta(days=n)


def pay(day, amount, merchant="", category="Other", **more):
    return {"spent_on": day.isoformat(), "amount": amount, "category": category,
            "merchant": merchant, "member": "Asha", **more}


def ask(book, rows=(), today=TODAY, **more):
    db.add([*rows], "text", "Asha", book)
    df = db.load_entries(book)
    return asker.next_question(df, db.expenses_of(df), db.facts(book), db.questions(book),
                               db.recurring(book), today, more.get("members", ["Asha", "Rahul"]))


def close(book, q, status="answered", day=TODAY):
    db.add_question(q.key, day, book)
    db.close_question(q.key, status, "", book)


# ---- each gap, yes and no ----

@pytest.mark.parametrize("rows, key", [
    ([pay(ago(3), 2000, "Ravi")], "person:ravi"),
    ([pay(ago(3), 1999, "Ravi")], None),
    ([pay(ago(3), 100, "Ravi"), pay(ago(9), 90, " RAVI ")], "person:ravi"),
    ([pay(ago(3), 100, "", note="Ravi"), pay(ago(9), 90, "Ravi")], "person:ravi"),
    ([pay(ago(3), 3000, "Meena", "Other income", kind="income")], "person:meena"),
    ([pay(ago(3), 3000, "", "", kind="transfer", to_member="Kumar")], "person:kumar"),
    ([pay(ago(3), 3000, "", "", kind="transfer", to_member="Rahul")], None),
    ([pay(ago(3), 3000, "Rahul")], None),                          # a member is known
    ([pay(ago(3), 3000, "", "", kind="transfer", to_member="Partner")], None),
    ([pay(ago(3), 3000, "Ravi", "Groceries")], None),              # the category says enough
    ([pay(ago(90), 3000, "Ravi")], None),                          # too old
    ([pay(ago(3), 3000, "9876543210")], None),
    ([pay(ago(3), 3000, "Ravi 98765 43210")], None),
    ([pay(ago(3), 3000, "", note="we all went out for lunch")], None),
    ([pay(ago(3), 3000, "City clinic")], None),
    ([pay(ago(3), 3000, "Ravi", note="மருத்துவமனை")], None),
    ([pay(ago(3), 9000, "Ravi", "Health"), pay(ago(2), 9000, "Ravi")], None),
])
def test_person(book, rows, key):
    q = ask(book, rows)
    assert (q.key if q else None) == key


@pytest.mark.parametrize("rows, asks", [
    ([pay(date(2026, 11, 5), 499, "Netflix", "Entertainment"),
      pay(date(2026, 12, 5), 520, "netflix", "Entertainment")], True),
    ([pay(ago(26), 1000, "Gym", "Education"), pay(ago(1), 1000, "Gym", "Education")], True),
    ([pay(ago(36), 1000, "Gym", "Education"), pay(ago(1), 1000, "Gym", "Education")], True),
    ([pay(ago(25), 1000, "Gym", "Education"), pay(ago(1), 1000, "Gym", "Education")], False),
    ([pay(ago(37), 1000, "Gym", "Education"), pay(ago(1), 1000, "Gym", "Education")], False),
    ([pay(ago(31), 1000, "Gym", "Education"), pay(ago(1), 1112, "Gym", "Education")], False),
    # a weekly shop is not a monthly payment
    ([pay(ago(1 + 7 * i), 300, "Market", "Groceries") for i in range(6)], False),
    ([pay(ago(31), 300, "Uber", "Transport"), pay(ago(1), 300, "Uber", "Transport")], False),
    ([pay(ago(31), 900, "Apollo", "Health"), pay(ago(1), 900, "Apollo", "Health")], False),
])
def test_repeat(book, rows, asks):
    q = ask(book, rows)
    assert (q.kind if q else None) == ("repeat" if asks else None)


def test_repeat_stops_when_a_recurring_entry_covers_it(book):
    rows = [pay(ago(31), 1000, "Gym", "Education"), pay(ago(1), 1000, "Gym", "Education")]
    assert ask(book, rows).key == "repeat:gym"
    plan = {"freq": "monthly", "day": 5, "start": TODAY.isoformat(), "active": True}
    db.save_recurring({**plan, "entry": pay(TODAY, 980, "Fees", "Education")}, book)
    assert ask(book) is None


@pytest.mark.parametrize("amount, days, category, others, asks", [
    (5000, 13, "Shopping", (900, 1000), True),
    (5000, 14, "Shopping", (900, 1000), False),
    (4999, 2, "Shopping", (900, 1000), False),
    (5000, 2, "Shopping", (1700, 1800), False),
    (5000, 2, "Shopping", (900,), False),              # no usual amount yet
    (9000, 2, "Education", (900, 1000), False),        # a need
    (9000, 2, "Health", (900, 1000), False),
])
def test_one_time(book, amount, days, category, others, asks):
    rows = [pay(ago(20 + i), a, f"Shop {i}", category) for i, a in enumerate(others)]
    q = ask(book, [*rows, pay(ago(days), amount, "Croma", category)])
    assert (q.kind if q else None) == ("one_time" if asks else None)
    if asks:
        assert q.subject == f"Croma, ₹5,000 on {ago(13).day} Dec 2026"


def test_keep(book):
    sundays = [date(2026, 11, 29), date(2026, 12, 6), date(2026, 12, 13)]
    assert ask(book, [pay(d, 800, f"Cafe {i}", "Restaurants")
                      for i, d in enumerate(sundays[1:])]) is None
    q = ask(book, [pay(sundays[0], 800, "Cafe 3", "Restaurants")])
    assert q.key == "keep:Eating out"
    assert q.text == "Is eating out on Sunday something you want to keep?"
    assert "ஞாயிற்றுக்கிழமை" in q.tamil
    # on other days the question names no day, and the running week does not count
    db.add([pay(date(2026, 12, 1) + timedelta(days=i), 90, "", "Restaurants") for i in range(4)],
           "text", "Asha", book)
    assert ask(book).text == "Is eating out something you want to keep?"


# ---- the rules ----

def all_gaps():
    return [pay(ago(3), 2500, "Ravi"),
            pay(ago(31), 499, "Netflix", "Education"), pay(ago(1), 499, "Netflix", "Education"),
            pay(ago(20), 300, "One", "Travel"), pay(ago(21), 300, "Two", "Travel"),
            pay(ago(2), 9000, "Hotel", "Travel"),
            *[pay(MON - timedelta(weeks=i), 100, "Zomato", "Restaurants") for i in range(3)]]


def test_order_one_a_day_and_never_twice(book):
    db.add(all_gaps(), "text", "Asha", book)
    kinds = []
    for i in range(6):
        day = TODAY + timedelta(days=i)
        if q := ask(book, today=day):
            kinds.append(q.kind)
            close(book, q, "answered" if i % 2 else "skipped", day)
        assert ask(book, today=day) is None
    assert kinds == ["person", "repeat", "one_time", "keep"]


def test_open_question_stays(book):
    q = ask(book, all_gaps())
    db.add_question(q.key, TODAY, book)
    assert ask(book, today=TODAY + timedelta(days=100)).key == q.key      # past its window
    db.soft_delete(int(db.load(book).query("merchant == 'Ravi'").id.iloc[0]), book)
    assert ask(book) is None                                             # one new gap a day
    assert ask(book, today=TODAY + timedelta(days=1)).kind == "repeat"


def test_nothing_on_the_first_day(book):
    assert ask(book) is None
    assert ask(book, [pay(TODAY, 3000, "Ravi")]) is None
    assert ask(book, today=TODAY + timedelta(days=1)).key == "person:ravi"


def test_a_known_fact_is_not_asked(book):
    db.save_fact("person", "Ravi", "rent", TODAY, book)
    assert ask(book, [pay(ago(3), 2500, "Ravi")]) is None


def test_an_explained_name_gets_no_one_time_question(book):
    q = ask(book, [pay(ago(20), 100, "a"), pay(ago(21), 100, "b"), pay(ago(2), 9000, "Ravi")])
    assert q.kind == "person"
    close(book, q, day=ago(1))
    assert ask(book) is None


def test_words_of_every_question(book):
    db.add([*all_gaps(), pay(ago(4), 700, "Shop 24"), pay(ago(5), 9_999_999, "Shop 24"),
            pay(ago(4), 7000, "Meena", "Other income", kind="income")], "text", "Asha", book)
    seen = set()
    for i in range(9):
        day = TODAY + timedelta(days=i)
        if q := ask(book, today=day):
            seen.add(q.key)
            close(book, q, day=day)
            assert not any(c.isdigit() or c == "₹" for c in q.tamil)
            assert q.options == told.OPTIONS[q.kind] and "—" not in q.text
            for value, _ in q.options:
                text = told.sentence({"kind": q.kind, "subject": q.subject, "value": value})
                assert text.endswith(".") and "{" not in text
    assert {"person:shop 24", "person:meena", "person:ravi"} <= seen


# ---- answers change the app ----

@pytest.mark.parametrize("today, start", [(date(2026, 12, 31), "2027-01-01"),
                                          (date(2027, 1, 31), "2027-02-01")])
def test_monthly_entry(book, today, start):
    db.add([pay(date(2026, 12, 31), 499, "Netflix", "Entertainment")], "text", "Asha", book)
    new = asker.monthly_entry("Netflix", db.load_entries(book), today)
    assert (new["day"], new["start"]) == (28, start)
    db.save_recurring(new, book)
    assert db.run_recurring(today, book) == 0                  # nothing more in this month
    assert db.run_recurring(date.fromisoformat(start) + timedelta(days=27), book) == 1
    assert db.run_recurring(date.fromisoformat(start) + timedelta(days=27), book) == 0


def week(book, **more):
    return review.facts(db.load(book), MON, {"cut": 15}, **more)


def test_kept_group_is_a_habit_but_not_a_step(book):
    db.add([pay(MON + timedelta(days=i), 200, "Swiggy", "Restaurants") for i in range(4)]
           + [pay(MON + timedelta(days=i), 100, "Uber", "Transport") for i in range(4)],
           "text", "Asha", book)
    db.save_fact("keep", "Food delivery", "keep", TODAY, book)
    db.save_fact("keep", "Cabs", "cut", TODAY, book)
    kept = told.kept(db.facts(book))
    assert kept == {"Food delivery"}
    got = week(book, kept=kept)
    assert [x["group"] for x in got["often"]] == ["Food delivery", "Cabs"]
    assert [x["group"] for x in review.steps(got)] == ["Cabs"] and got["step"]["group"] == "Cabs"
    assert week(book, kept={"Food delivery", "Cabs"})["step"] is None


def test_one_time_is_not_extra_but_stays_in_the_totals(book):
    db.add([pay(MON - timedelta(weeks=i), 1000, "Store", "Shopping") for i in range(3)]
           + [pay(MON + timedelta(days=1), 12000, "Croma", "Shopping")], "text", "Asha", book)
    assert week(book)["leaks"][0]["amount"] == 12000
    subject = f"Croma, ₹12,000 on {MON.day + 1} Dec 2026"
    db.save_fact("one_time", subject, "again", TODAY, book)
    assert told.once(db.facts(book), db.load(book)) == set()
    db.save_fact("one_time", subject, "once", TODAY, book)
    got = week(book, once=told.once(db.facts(book), db.load(book)))
    assert got["leaks"] == [] and got["step"] is None
    assert got["total"] == got["group_total"] == 13000 and got["once"] == 12000


# ---- the family's own words ----

Q = asker.Question("person:ravi", "person", "Ravi", "What?", "", told.OPTIONS["person"])


@pytest.mark.parametrize("raw, value", [
    ('{"value": "loan"}', "loan"), ('sure {"value": "rent"} ok', "rent"), ('{"value": ""}', ""),
    ('{"value": "yes"}', ""), ('{"value": ["loan"]}', ""), ('{"value": nul', ""), ("", ""),
    ("[1]", ""), ('{"other": 1}', "")])
def test_clean_reply(raw, value):
    assert asker.clean_reply(raw, Q) == value


def test_parse_reply_makes_one_call(monkeypatch):
    calls = []

    def chat(messages, shape, name, max_tokens, call):
        calls.append((messages, shape, max_tokens, call))
        return '{"value": "loan"}', "stop"
    monkeypatch.setattr(sarvam, "_chat", chat)
    assert asker.parse_reply(Q, "kadan") == "loan"
    (messages, shape, room, call), = calls
    assert room >= 1500 and call == "read" and "kadan" in messages[-1]["content"]
    assert shape["properties"]["value"]["enum"][-1] == ""


# ---- the screens ----

def start(app, rows):
    today = app_today(app)
    path = book_path(app)
    db.add([{**r, "spent_on": (today - timedelta(days=r.pop("days"))).isoformat()}
            for r in [dict(r) for r in rows]], "text", "Me", path)
    return show(app, "Review"), path


def app_today(app):
    return app.session_state["ran"][1]


def late(days, amount, merchant, category="Other"):
    return {"days": days, "amount": amount, "merchant": merchant, "category": category,
            "member": "Me"}


def test_card_tap_then_change_and_delete(app):  # noqa: F811
    assert "One question for today" not in words(app)
    start(app, [late(3, 2500, "Ra<b>vi*")])
    text = words(app)
    assert "One question for today" in text and "Ra&lt;b&gt;vi*" in text and "Ra<b>vi" not in text
    path = book_path(app)
    assert [q["status"] for q in db.questions(path)] == ["open"]
    press(app, "Help at home")
    assert "One question for today" not in words(app)
    assert db.facts(path)[0]["value"] == "help"
    show(app, "More")
    row = next(b for b in app.button if (b.key or "").startswith("facts-"))
    assert "helps at home" in row.label
    row.click().run()
    next(r for r in app.radio if r.label == "Choose the right answer").set_value("rent")
    press(app, "Save answer")
    assert db.facts(path)[0]["value"] == "rent"
    next(b for b in app.button if (b.key or "").startswith("facts-")).click().run()
    press(app, "Delete this fact")
    assert db.facts(path) == [] and "Nothing yet" in words(app)
    show(app, "Review")
    assert "One question for today" not in words(app)
    show(app, "More")
    press(app, "Answer an earlier question")
    next(r for r in app.radio if r.label == "Your answer").set_value("gift")
    press(app, "Save answer")
    assert db.facts(path)[0]["value"] == "gift"


def test_card_skip(app):  # noqa: F811
    start(app, [late(3, 2500, "Ravi")])
    press(app, "Skip")
    assert "One question for today" not in words(app)
    assert db.questions(book_path(app))[0]["status"] == "skipped"
    assert db.facts(book_path(app)) == []


def test_card_own_words(app, monkeypatch):  # noqa: F811
    _, path = start(app, [late(3, 2500, "Ravi")])
    replies = iter(["", "loan"])
    monkeypatch.setattr(asker, "parse_reply", lambda q, text: next(replies))
    press(app, "Use my words")
    assert "no words to read" in words(app)
    next(t for t in app.text_input if (t.key or "").endswith("typed") and "question" in t.key
         ).set_value("adhu kadan")
    press(app, "Use my words")
    assert "Tap one of the answers" in words(app) and "Help at home" in words(app)
    press(app, "Use my words")
    assert db.facts(path)[0]["value"] == "loan"


def test_monthly_yes_adds_one_entry(app):  # noqa: F811
    _, path = start(app, [late(31, 499, "Netflix", "Education"),
                          late(1, 499, "Netflix", "Education")])
    press(app, "Yes, every month")
    entries = db.recurring(path)
    assert len(entries) == 1 and entries[0]["start"][:7] > app_today(app).isoformat()[:7]
    assert len(db.load(path)) == 2
    for value, active in (("no", 0), ("yes", 1), ("yes", 1)):
        show(app, "More")
        next(b for b in app.button if (b.key or "").startswith("facts-")).click().run()
        next(r for r in app.radio if r.label == "Choose the right answer").set_value(value)
        press(app, "Save answer")
        assert [r["active"] for r in db.recurring(path)] == [active]


@pytest.mark.parametrize("today", [TODAY + timedelta(days=i) for i in range(8)])
def test_demo_family_has_one_good_question(book, today):
    demo.build(book, today)
    q = ask(book, today=today)
    assert q.text == "Is eating out on Sunday something you want to keep?"


def test_demo_keep_changes_the_step(app):  # noqa: F811
    app.session_state["view"] = "Demo family"
    app.run()
    show(app, "Review")
    press(app, "Keep it")
    db.save_fact("keep", "Food delivery", "keep", app_today(app), book_path(app))
    show(app, "Review")
    text = words(app)
    assert "Food delivery" in text and "I offer no step for it" in text
    step = next(r for r in app.radio if r.label == "Choose together")
    assert not any("Food delivery" in o for o in step.options)
