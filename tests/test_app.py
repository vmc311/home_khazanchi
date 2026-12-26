"""Runs the real screens with a stand-in for Sarvam."""
from datetime import timedelta

import pytest
from streamlit.testing.v1 import AppTest

from core import books, db, sarvam

ROW = {"kind": "expense", "amount": 450.0, "category": "Restaurants", "merchant": "Swiggy",
       "note": "", "fee": None, "account": "", "to_account": "", "member": "", "to_member": ""}


@pytest.fixture
def app():
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.query_params["book"] = books.new_token()
    at.run()
    assert not at.exception, at.exception
    return at


def book_path(at):
    return at.session_state["open_path"]


def press(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, at.exception
    return at


def field(kind, label):
    return next(x for x in kind if x.label == label)


def show(at, page):
    at.session_state["goto"] = page
    at.run()
    assert not at.exception, at.exception
    return at


def words(at):
    kinds = (at.text, at.info, at.success, at.warning, at.error, at.markdown, at.caption,
             at.subheader, at.get("html"))
    text = " ".join(str(getattr(x, "value", None) or x.proto.body) for k in kinds for x in k)
    return text + " ".join(b.label for b in at.button)


def say(at, monkeypatch, rows, status="ok"):
    show(at, "Log")

    def parse(text, today, **context):
        return sarvam.ParseResult([{**ROW, "spent_on": (
            today - timedelta(days=r.pop("ago", 0))).isoformat(), **r} for r in
            [dict(r) for r in rows]], status)
    monkeypatch.setattr(sarvam, "parse_expenses", parse)
    at.text_input(key=f"typed{at.session_state['form']}").set_value("Swiggy la 450").run()
    return press(at, "Read my expenses")


def test_opens_on_the_log_with_no_setup(app):
    assert "What did you spend today?" in words(app)


def test_voice_save_opens_the_entries(app, monkeypatch):
    say(app, monkeypatch, [{}, {"amount": 80.0, "category": "Transport", "merchant": "Auto"}])
    assert "Check before you save" in words(app)
    press(app, "Save 2 entries")
    assert app.session_state["page"] == "Entries"
    text = words(app)
    assert "Saved 2 entries" in text and "₹530" in text
    assert "**Swiggy** *₹450*" in text and "**Auto** *₹80*" in text
    assert "₹23,400 a year" in text
    press(app, "Undo this save")
    assert db.load(book_path(app)).empty


def test_missing_amount_stops_the_save(app, monkeypatch):
    say(app, monkeypatch, [], "failed")
    assert "could not read the reply" in words(app)
    press(app, "Save")
    assert "Fill in: amount" in words(app)
    press(app, "Cancel")
    assert "What did you spend today?" in words(app)


def test_remove_one_of_three_drafts(app, monkeypatch):
    say(app, monkeypatch, [{"merchant": m, "amount": a} for m, a in
                           (("One", 1.0), ("Two", 2.0), ("Three", 3.0))])
    [b for b in app.button if b.label == "Remove this entry"][1].click().run()
    press(app, "Save 2 entries")
    assert sorted(db.load(book_path(app)).merchant) == ["One", "Three"]


def test_edit_and_delete_from_a_row(app, monkeypatch):
    say(app, monkeypatch, [{}])
    press(app, "Save")
    row = next(b for b in app.button if (b.key or "").startswith("row-"))
    row.click().run()
    assert not app.exception, app.exception
    field(app.number_input, "Amount (₹)").set_value(500.0)
    press(app, "Save entry")
    assert db.load(book_path(app)).amount.tolist() == [500]
    next(b for b in app.button if (b.key or "").startswith("row-")).click().run()
    press(app, "Delete entry")
    assert db.load(book_path(app)).empty
    press(app, "Undo delete")
    assert len(db.load(book_path(app))) == 1


def test_review_opens_only_after_four_days(app, monkeypatch):
    say(app, monkeypatch, [{"ago": i} for i in range(3)])
    press(app, "Save 3 entries")
    assert "1 more logged day" in words(app)
    show(app, "Review")
    assert "First, fill the book" in words(app)
    assert "Where money leaked" not in words(app)
    say(app, monkeypatch, [{"ago": 3}])
    press(app, "Save")
    press(app, "See what these entries show")
    assert "Where money leaked" in words(app)


def test_nudge_comes_once(app, monkeypatch):
    say(app, monkeypatch, [{}] * 5)
    press(app, "Save 5 entries")
    assert "Can you join the next two" in words(app)
    press(app, "Not now")
    say(app, monkeypatch, [{}])
    press(app, "Save")
    assert "Can you join the next two" not in words(app)


def test_demo_pages(app):
    app.session_state["view"] = "Demo family"
    app.run()
    assert not app.exception, app.exception
    assert app.session_state["page"] == "Entries"
    for name in ("Who", "Accounts", "Budgets", "Days"):
        app.session_state["view_entries"] = name
        app.run()
        assert not app.exception, app.exception
    show(app, "Review")
    text = words(app)
    assert "Food delivery" in text and "₹1,040" in text and "Your step worked" in text
    press(app, "Keep this step")
    assert "The next review checks it" in words(app)
    for page in ("Goal", "More"):
        show(app, page)
    press(app, "Start the demo again")


def test_setup_keeps_budgets_and_records_the_goal(app):
    show(app, "Entries")
    app.session_state["view_entries"] = "Budgets"
    app.run()
    next(n for n in app.number_input if (n.key or "").startswith("budget-")).set_value(4000)
    press(app, "Save budget")
    show(app, "More")
    field(app.number_input, "Amount you need (₹)").set_value(60000)
    press(app, "Save")
    show(app, "Goal")
    field(app.number_input, "I set aside (₹)").set_value(2000)
    press(app, "Record it")
    assert "₹2,000" in words(app)
    show(app, "Entries")
    app.session_state["view_entries"] = "Budgets"
    app.run()
    assert "₹4,000" in words(app)


def test_recurring_rent_is_added(app):
    show(app, "More")
    press(app, "Add a recurring entry")
    app.session_state["rnew-0-freq"] = "daily"
    app.session_state["rnew-0-amount"] = 60.0
    press(app, "Add a recurring entry")
    press(app, "Save recurring entry")
    assert len(db.load(book_path(app))) in (0, 1)
    app.run()
    assert len(db.load(book_path(app))) == 1


def test_no_spend_day(app):
    press(app, "No spend today")
    assert "No spend today" not in [b.label for b in app.button]


def test_voice_failure_still_shows_text(app, monkeypatch):
    def broken(script):
        raise RuntimeError("down")
    monkeypatch.setattr(sarvam, "speak", broken)
    app.session_state["view"] = "Demo family"
    app.run()
    show(app, "Review")
    press(app, "Listen in Tamil")
    assert "Sarvam did not answer" in words(app)
    assert "₹1,040" in words(app)
