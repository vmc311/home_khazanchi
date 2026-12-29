"""Runs the real screens with a stand-in for Sarvam."""
from datetime import date, timedelta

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
    return press(press(at, "Start our book"), "Log an expense first")  # past the landing page


def book_path(at):
    return at.session_state["open_path"]


def press(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, at.exception
    return at


def field(kind, label):
    return next(x for x in kind if x.label == label)


def show(at, page):
    if page == "Entries":                               # they are the second part of Track
        at.session_state["track-view"] = "Entries"
    at.session_state["goto"] = page
    at.run()
    assert not at.exception, at.exception
    return at


def words(at):
    kinds = (at.text, at.info, at.success, at.warning, at.error, at.markdown, at.caption,
             at.subheader, at.get("html"))
    text = " ".join(str(getattr(x, "value", None) or x.proto.body) for k in kinds for x in k)
    return text + " ".join(b.label for b in at.button)


def say(at, monkeypatch, rows, status="ok", intent="log", item=""):
    show(at, "Log")

    def parse(text, today, **context):
        return sarvam.ParseResult([{**ROW, "spent_on": (
            today - timedelta(days=r.pop("ago", 0))).isoformat(), **r} for r in
            [dict(r) for r in rows]], status, intent, item)
    monkeypatch.setattr(sarvam, "parse_expenses", parse)
    at.text_input(key=f"typed{at.session_state['form']}").set_value("Swiggy la 450").run()
    return press(at, "Tell Khazanchi")


def test_opens_on_the_log_with_no_setup(app):
    assert "Today so far" in words(app)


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
    assert "Today so far" in words(app)


def test_the_check_shows_what_was_understood(app, monkeypatch):
    say(app, monkeypatch, [{}, {"amount": 80.0, "category": "Transport", "merchant": "Auto"}])
    text = words(app)
    assert "<mark>Swiggy</mark>" in text and "<mark>450</mark>" in text
    assert "<strong>Swiggy</strong><b>₹450</b><small>Restaurants · Today</small>" in text
    labels = [b.label for b in app.button]
    assert labels.index("Save 2 entries") < labels.index("Remove this entry")
    assert not any(e.proto.expanded for e in app.expander)     # the boxes are optional
    assert "Save with my changes" not in labels


def test_the_summary_shows_the_edited_values_and_they_are_saved(app, monkeypatch):
    say(app, monkeypatch, [{}])
    field(app.number_input, "Amount (₹)").set_value(500.0).run()
    field(app.text_input, "Shop").set_value("Zomato").run()
    text = words(app)
    assert "<strong>Zomato</strong><b>₹500</b>" in text and "<mark>Swiggy</mark>" in text
    press(app, "Save with my changes")
    saved = db.load(book_path(app))
    assert (saved.amount.tolist(), saved.merchant.tolist()) == ([500], ["Zomato"])


def test_a_cleared_amount_is_marked_and_blocked(app, monkeypatch):
    say(app, monkeypatch, [{}])
    field(app.number_input, "Amount (₹)").set_value(0.0).run()
    assert "<b>?</b>" in words(app) and "Fill in: amount" in words(app)
    press(app, "Save")
    assert app.error[0].value == "Fill in: amount." and db.load(book_path(app)).empty


def test_by_hand_has_no_summary_and_saves_below_the_fields(app):
    press(app, "Fill in by hand")
    assert 'class="got"' not in words(app) and "Change something" not in words(app)
    field(app.number_input, "Amount (₹)").set_value(60.0).run()
    labels = [b.label for b in app.button]
    assert labels.index("Add another entry") < labels.index("Save")
    press(app, "Save")
    assert db.load(book_path(app)).amount.tolist() == [60]


def test_a_bill_photo_shows_what_was_read(app):
    app.session_state["drafts"] = [{**ROW, "member": "Me", "spent_on": date.today().isoformat(),
                                    "merchant": "Fresh Mart", "account_id": None}]
    app.session_state["heard"], app.session_state["batch"] = "", 1
    app.session_state["status"], app.session_state["source"] = "ok", "bill"
    app.run()
    assert not app.exception, app.exception
    assert "<strong>Fresh Mart</strong>" in words(app) and "I heard" not in words(app)
    press(app, "Save")
    assert db.load(book_path(app)).merchant.tolist() == ["Fresh Mart"]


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
    assert "Where the extra is" not in words(app)
    say(app, monkeypatch, [{"ago": 3}])
    press(app, "Save")
    press(app, "See what these entries show")
    assert "Where the extra is" in words(app)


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
    assert app.session_state["page"] == "Log"          # the demo starts with the voice
    show(app, "Entries")
    for name in ("Who", "Accounts", "Budgets", "Days"):
        app.session_state["view_entries"] = name
        app.run()
        assert not app.exception, app.exception
    show(app, "Review")
    text = words(app)
    assert "Food delivery" in text and "₹755" in text and "Your step worked" in text
    press(app, "Keep this step")
    assert "The next review checks it" in words(app)
    for page in ("Goal", "Deals", "More"):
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
    assert "₹755" in words(app)


HEADPHONES = {"amount": 4000.0, "category": "Shopping", "merchant": "Croma"}


def test_ask_gives_facts_and_saves_nothing(app, monkeypatch):
    app.session_state["view"] = "Demo family"
    app.run()
    before = len(db.load(book_path(app)))
    say(app, monkeypatch, [HEADPHONES], intent="ask", item="headphones")
    text = words(app)
    assert "2 months of your plan for School fund" in text
    assert ">₹</i>4,000" in text and "Wait one day" in text
    monkeypatch.setattr(sarvam, "word_answer", lambda item, facts: "இதை வாங்காதீர்கள் [GOAL_TIME]")
    monkeypatch.setattr(sarvam, "speak", lambda text, codec="mp3": b"sound")
    press(app, "Hear it in Tamil")
    assert "வாங்காதீர்கள்" not in words(app) and "முடிவு உங்களுடையது" in words(app)
    assert len(db.load(book_path(app))) == before
    press(app, "Buy it")
    assert "Check before you save" in words(app)
    press(app, "Save")
    assert len(db.load(book_path(app))) == before + 1


def test_wait_one_day_asks_again(app, monkeypatch):
    say(app, monkeypatch, [HEADPHONES], intent="ask", item="headphones")
    press(app, "Wait one day")
    assert "Do you still want this?" not in words(app)
    path = book_path(app)
    entry = db.open_wishes(path)[0]
    db._run(path, "UPDATE wishes SET asked_on = '2026-01-01' WHERE id = ?", (entry["id"],))
    app.run()
    assert "Do you still want this?" in words(app)
    press(app, "Yes, I bought it")
    assert "Check before you save" in words(app)
    press(app, "Save")
    assert db.load(path).spent_on.tolist() != ["2026-01-01"]
    assert db.open_wishes(path) == []


def test_missing_price_and_fixed_replies(app, monkeypatch):
    say(app, monkeypatch, [{**HEADPHONES, "amount": None}], intent="ask", item="headphones")
    assert "Show me the facts" in words(app)
    press(app, "Close")
    say(app, monkeypatch, [], intent="advice")
    assert "SEBI" in words(app)
    press(app, "Close")


def test_live_scenarios_run(app, monkeypatch):
    def parse(text, today, **context):
        sarvam._note("read", 0, 0.02, "Sarvam-105B")
        row = {**ROW, **HEADPHONES, "spent_on": today.isoformat()}
        return sarvam.ParseResult([row], "ok", "ask", "headphones")
    monkeypatch.setattr(sarvam, "parse_expenses", parse)
    monkeypatch.setattr(sarvam, "word_answer", lambda item, facts: "இது [GOAL_TIME] பணம்.")
    app.session_state["view"] = "Demo family"
    app.run()
    show(app, "Log")
    press(app, "See live scenarios")
    app.button(key="live3").click().run()
    assert not app.exception, app.exception
    assert "As expected." in words(app) and "Passed" in words(app)
    app.button(key="live0").click().run()
    assert "Not as expected" in words(app)
