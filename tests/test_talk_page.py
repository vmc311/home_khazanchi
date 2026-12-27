"""The Talk page: the voice first, examples for a visitor, and quiet second actions."""
from datetime import date, timedelta

import pytest
from streamlit.testing.v1 import AppTest

from core import db, demo, review, sarvam
from core.ledger import rupees
from tests.test_app import app, book_path, field, press, show, words  # noqa: F401


@pytest.fixture
def visitor(app):  # noqa: F811
    app.session_state["view"] = "Demo family"
    app.run()
    assert not app.exception, app.exception
    return app


def labels(at):
    return [b.label for b in at.button]


def test_an_example_only_fills_the_field(visitor, monkeypatch):
    calls = []
    monkeypatch.setattr(sarvam, "_chat", lambda *a: calls.append(a) or ("{}", "stop"))
    assert visitor.session_state["page"] == "Log"
    for sentence in demo.SAY:
        press(visitor, sentence)
        assert field(visitor.text_input, "Or type it").value == sentence
    assert not calls and "drafts" not in visitor.session_state


def test_the_tapped_example_is_what_sarvam_reads(visitor, monkeypatch):
    heard = []

    def parse(text, today, **context):
        heard.append(text)
        return sarvam.ParseResult([], "none")
    monkeypatch.setattr(sarvam, "parse_expenses", parse)
    press(visitor, demo.SAY[0])
    press(visitor, "Tell Khazanchi")
    assert heard == [demo.SAY[0]]
    press(visitor, "Cancel")
    press(visitor, demo.SAY[1])                   # a new form has a new field
    assert field(visitor.text_input, "Or type it").value == demo.SAY[1]


def test_an_example_replaces_a_recording(visitor):
    form = visitor.session_state["form"]
    visitor.session_state[f"audio{form}"] = None
    press(visitor, demo.SAY[0])
    assert visitor.session_state["form"] == form  # nothing was recorded, so nothing is reset


def test_own_book_has_one_example_and_no_demo_parts(app):  # noqa: F811
    assert "For example" in words(app)
    assert not set(demo.SAY) & set(labels(app)) and "See live scenarios" not in labels(app)
    press(app, "No spend today")
    db.add([{"spent_on": "2026-01-01", "amount": 5, "category": "Other", "merchant": "",
             "note": ""}], "text", "Me", book_path(app))
    app.run()
    assert "For example" not in words(app)


def row(day, amount=5, category="Other", merchant=""):
    return {"spent_on": day.isoformat(), "amount": amount, "category": category,
            "merchant": merchant, "note": ""}


def test_the_order_of_the_page(visitor):
    # on a Sunday the demo family has an expense today already, and then this button is not there
    entries = db.load(book_path(visitor))
    for i in entries[entries.spent_on == date.today().isoformat()].id:
        db.soft_delete(int(i), book_path(visitor))
    visitor.run()
    got = labels(visitor)
    assert got[got.index(demo.SAY[0]):] == [
        *demo.SAY, "Tell Khazanchi", "Add from a UPI screenshot", "See where it leaked", "Fill in by hand", "No spend today",
        "See live scenarios"]


def test_no_spend_today_hides_on_a_logged_day(app):  # noqa: F811
    assert "No spend today" in labels(app)
    db.add([row(date.today())], "text", "Me", book_path(app))
    app.run()
    assert "No spend today" not in labels(app)


def test_talk_has_one_job(visitor):
    text = words(visitor)
    for gone in ("of 7 days", 'class="cal"', "One question for today", "Choose one goal"):
        assert gone not in text
    assert text.count('class="sig-top"') == 1


def test_the_upi_page_opens_and_closes(visitor):
    press(visitor, "Add from a UPI screenshot")
    assert "Find my payments" in labels(visitor) and "Tell Khazanchi" not in labels(visitor)
    press(visitor, "Cancel")
    assert "Tell Khazanchi" in labels(visitor)


def test_the_goal_prompt_lives_on_savings(app):  # noqa: F811
    show(app, "Goal")
    press(app, "Choose a goal")
    assert app.session_state["last_page"] == "More" and "Family and goal" in words(app)


# ---- the one insight ----

SUNDAY = date(2026, 12, 27)


def draw_card(path, day):
    from datetime import date

    from ui import insight
    from ui.common import Book
    insight.card(Book(path, "token", date.fromisoformat(day), False))


def card(path, day):
    at = AppTest.from_function(draw_card, args=(path, day.isoformat()), default_timeout=30).run()
    assert not at.exception, at.exception
    return words(at)


def draw_review_page(path, day):
    from datetime import date

    from ui import review
    from ui.common import Book
    review.screen(Book(path, "token", date.fromisoformat(day), False))


@pytest.mark.parametrize("ago", range(7))           # every day of the week
def test_the_leak_is_the_one_on_the_review_page(book, ago, monkeypatch):
    today, seen = SUNDAY - timedelta(days=ago), []
    demo.build(book, today)
    text = card(book, today)
    real = review.facts
    monkeypatch.setattr(review, "facts", lambda *a: seen.append(real(*a)) or seen[-1])
    AppTest.from_function(draw_review_page, args=(book, today.isoformat()),
                          default_timeout=30).run()
    assert f"<b>{rupees(sum(x['amount'] for x in seen[0]['leaks']))}</b>" in text
    assert ("leaked this week" if ago == 0 else "leaked last week") in text
    assert "saving" not in text and "See where it leaked" in text


def test_the_card_opens_the_review(visitor):
    press(visitor, "See where it leaked")
    assert visitor.session_state["page"] == "Review"


def four_days(path, *more):
    """Enough days for an insight, and nothing in them to say."""
    db.add([*(row(SUNDAY - timedelta(days=i)) for i in range(4)), *more], "text", "Me", path)


def add_rent(path, day):
    db.save_recurring({"freq": "monthly", "day": day.day, "start": "2026-01-01", "active": True,
                       "entry": {"kind": "expense", "amount": 22000, "category": "Rent",
                                 "merchant": "House rent", "member": "Me"}}, path)


def test_no_insight_before_enough_days(book):
    db.add([row(SUNDAY, 450, "Restaurants", "Swiggy") for _ in range(4)], "text", "Me", book)
    assert "sig-top" not in card(book, SUNDAY)


def test_a_deal_comes_before_a_bill(book):
    four_days(book, row(SUNDAY, 349, "Utilities", "Jio"))
    add_rent(book, SUNDAY + timedelta(days=3))
    text = card(book, SUNDAY)
    assert "less a year" in text and "See the deals" in text and "House rent" not in text


def test_a_bill_within_a_week(book):
    four_days(book)
    assert "sig-top" not in card(book, SUNDAY)          # nothing true to say, so nothing
    add_rent(book, SUNDAY + timedelta(days=3))
    text = card(book, SUNDAY)
    assert "₹22,000" in text and "for House rent" in text and "30 Dec" in text


# ---- what moved to Entries ----

def test_the_week_and_the_bills_are_on_entries(visitor):
    show(visitor, "Entries")
    text = words(visitor)
    assert "of 7 days" in text and 'class="cal"' in text and "planned" in text


def test_entries_answer_one_question(visitor):
    show(visitor, "Entries")
    text = words(visitor)
    assert "Where did our money go?" in text and "Largest: Rent ₹22,000" in text
    before = sum((b.key or "").startswith("row-") for b in visitor.button)
    visitor.text_input(key="find").set_value("Zomato").run()
    assert "Only the entries that match" in words(visitor)
    assert 0 < sum((b.key or "").startswith("row-") for b in visitor.button) < before


def test_budgets_and_income_keep_their_place(visitor):
    show(visitor, "Entries")
    for view, line in (("Budgets", "budget</span>"), ("Who", "Received this month")):
        visitor.session_state["view_entries"] = view
        visitor.run()
        assert line in words(visitor)


def draw_ticket(path, hour):
    from datetime import date

    from ui import entries
    from ui.common import Book
    entries.ticket(Book(path, "token", date(2026, 12, 27), False, hour))


def test_the_evening_line_is_in_the_ticket(book):
    db.add([row(SUNDAY, 450, "Restaurants", "Swiggy"), row(SUNDAY, 80)], "text", "Me", book)
    noon, evening = (words(AppTest.from_function(draw_ticket, args=(book, hour),
                                                 default_timeout=30).run()) for hour in (12, 19))
    assert "Today: ₹530 in 2 expenses." in noon and "Hear it in Tamil" not in noon
    assert "The largest was Swiggy" in evening and "Hear it in Tamil" in evening


def test_the_examples_go_after_the_first_recording(visitor):
    assert demo.SAY[0] in labels(visitor)
    visitor.session_state["spoke"] = True
    visitor.run()
    assert not visitor.exception and demo.SAY[0] not in labels(visitor)
    assert "Tell Khazanchi" in labels(visitor)
