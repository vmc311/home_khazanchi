"""Runs the real screens with a stand-in for Sarvam."""
from datetime import timedelta

import pytest
from streamlit.testing.v1 import AppTest

from core import books, sarvam

ROW = {"amount": 450.0, "category": "Restaurants", "merchant": "Swiggy", "note": "",
       "spent_on": "2026-01-01", "fee": None}


@pytest.fixture
def app():
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.query_params["book"] = books.new_token()
    return at.run()


def press(at, label):
    button = next(b for b in at.button if b.label == label)
    button.click().run()
    assert not at.exception, at.exception
    return at


def words(at):
    return " ".join(str(x.value) for kind in (at.text, at.info, at.success, at.warning, at.error,
                                              at.markdown, at.caption, at.subheader) for x in kind)


def say(at, monkeypatch, result):
    monkeypatch.setattr(sarvam, "parse_expenses", lambda text, today: result(today))
    at.text_input(key=f"typed{at.session_state['form']}").set_value("Swiggy la 450").run()
    return press(at, "Read my expenses")


def today_row(today):
    return sarvam.ParseResult([{**ROW, "spent_on": today.isoformat()}], "ok")


def test_opens_on_the_log_with_no_setup(app):
    assert not app.exception
    assert "What did you spend today?" in words(app)


def test_first_save_gives_a_yearly_figure_then_nudges_once(app, monkeypatch):
    say(app, monkeypatch, today_row)
    press(app, "Save")
    assert "₹23,400 a year" in words(app)
    assert "choose one goal" in words(app)
    for n in range(2, 7):
        say(app, monkeypatch, today_row)
        press(app, "Save")
        assert ("Can you join the next two" in words(app)) == (n >= 5)
        if n == 5:
            press(app, "Not now")
            app.session_state["after_save"] = app.session_state["after_save"]
            break
    say(app, monkeypatch, today_row)
    press(app, "Save")
    assert "Can you join the next two" not in words(app)


def test_failed_reply_is_not_called_no_expense(app, monkeypatch):
    say(app, monkeypatch, lambda today: sarvam.ParseResult(status="failed"))
    assert "could not read the reply" in words(app)
    press(app, "Save")
    assert "Add an amount first" in words(app)
    press(app, "Cancel")


def test_demo_review_and_step(app):
    app.session_state["view"] = "Demo family"
    app.run()
    assert not app.exception, app.exception
    text = words(app)
    assert "Food delivery: ₹1,040" in text
    assert "Your step worked" in text
    press(app, "Keep this step")
    assert "The next review checks it" in words(app)
    press(app, "Start the demo again")


def test_no_spend_day(app):
    press(app, "No spend today")
    assert "No spend today" not in [b.label for b in app.button]


def test_setup_and_goal(app):
    next(n for n in app.number_input if n.label == "Amount you need (₹)").set_value(60000)
    press(app, "Save")
    next(n for n in app.number_input if n.label == "I set aside (₹)").set_value(2000)
    press(app, "Record it")
    assert "₹2,000" in words(app)
    press(app, "Undo the last one")


def test_voice_failure_still_shows_text(app, monkeypatch):
    def broken(script):
        raise RuntimeError("down")
    monkeypatch.setattr(sarvam, "speak", broken)
    app.session_state["view"] = "Demo family"
    app.run()
    press(app, "Listen in Tamil")
    assert "Sarvam did not answer" in words(app)
    assert "Food delivery: ₹1,040" in words(app)
