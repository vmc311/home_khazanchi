"""The Talk page: the voice first, examples for a visitor, and quiet second actions."""
import pytest

from core import db, demo, sarvam
from tests.test_app import app, book_path, field, press, show, words  # noqa: F401
from ui import deals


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


def test_the_order_of_the_page(visitor, monkeypatch):
    monkeypatch.setattr(deals, "teaser", lambda book: __import__("streamlit").button("Teaser"))
    visitor.run()
    got = labels(visitor)
    order = [demo.SAY[0], "Tell Khazanchi", "Teaser", "Fill in by hand", "No spend today",
             "Keep it", "See live scenarios"]
    assert [x for x in got if x in order] == order


def test_a_missing_goal_has_a_button(app):  # noqa: F811
    assert "Choose one goal" not in labels(app)
    db.add([{"spent_on": "2026-01-01", "amount": 5, "category": "Other", "merchant": "",
             "note": ""}], "text", "Me", book_path(app))
    app.run()
    assert "Open **More**" not in words(app)
    press(app, "Choose one goal")
    assert app.session_state["last_page"] == "More" and "Family and goal" in words(app)


def test_a_family_with_a_goal_is_not_asked(visitor):
    assert "Choose one goal" not in labels(visitor)
