"""The spoken review: short lines, captions, and numbers that the page shows too."""
import re
from datetime import date, timedelta

import pytest

from core import db, demo, review, sarvam, speech
from test_app import app, press, show, words  # noqa: F401
from ui import player

SUNDAY = date(2026, 12, 27)
BASE = {"partial": False, "days": 7, "win": {"kind": "days", "days": 7}, "leaks": [], "often": [],
        "new": False, "step": None, "last_step": None}
CABS = {"group": "Cabs", "amount": 425, "orders": 2, "week": 630, "fees": 0, "usual": 205}


def lines_of(book, today):
    demo.build(book, today)
    week = review.review_week(today)
    return speech.review_parts(review.facts(db.load(book), week, demo.FAMILY))


def open_review(at):
    at.session_state["view"] = "Demo family"
    at.run()
    return show(at, "Review")


def heard(monkeypatch, fail=()):
    """A stand-in for the voice. It fails for the calls with these numbers."""
    calls = []

    def speak(text):
        calls.append(text)
        if len(calls) - 1 in fail:
            raise RuntimeError("down")
        return b"mp3"
    monkeypatch.setattr(sarvam, "speak", speak)
    return calls


@pytest.mark.parametrize("today", [SUNDAY - timedelta(days=i) for i in range(7)])
def test_both_languages_say_the_same_numbers(book, today):
    parts = lines_of(book, today)
    assert [p["card"] for p in parts] == ["win", "extra", "extra", "step"]
    said = []
    for p in parts:
        numbers = [int(n.replace(",", "")) for n in re.findall(r"₹([\d,]+)", p["en"])]
        assert all(speech.tamil_number(n) in p["ta"] for n in numbers)
        assert not re.search(r"[A-Za-z0-9₹]", p["ta"])
        said += numbers
    assert said == [650, 1740, 755, 372]


def test_every_spoken_number_is_on_the_page_without_a_tap(app):  # noqa: F811
    text = words(open_review(app))
    radio = next(r for r in app.radio if r.label == "Choose together")
    first = " ".join(x.proto.body for x in app.get("html")) + " ".join(radio.options)
    for amount in ("₹650 lower than usual", "₹1,740", "more than usual", "+₹755", "about ₹372"):
        assert amount in first or amount in text, amount


@pytest.mark.parametrize("change, english", [
    ({"leaks": [CABS]}, "All of it is cabs."),
    ({}, "No large extra this week."),
    ({"new": True}, "No usual week yet. It needs two earlier weeks."),
    ({"win": {"kind": "goal", "amount": 2000}}, "Hello. Good news. You set aside ₹2,000 for your goal."),
    ({"win": {"kind": "days", "days": 1}}, "Hello. You logged 1 of 7 days."),
    ({}, "Thank you. See you next Sunday.")])
def test_other_weeks(change, english):
    parts = speech.review_parts({**BASE, **change})
    assert english in [p["en"] for p in parts]
    assert speech.review_script({**BASE, **change}) == " ".join(p["ta"] for p in parts)


def test_after_the_sunday_it_is_last_week():
    step = {"group": "Cabs", "before": 630, "value": 315}
    text = [p["en"] for p in speech.review_parts({**BASE, "leaks": [CABS], "step": step}, True)]
    assert "Extra last week: ₹425 more than usual." in text
    assert text[-1] == "This week, cabs one time less. About ₹315. Thank you."


def test_one_call_for_each_line_and_none_again(app, monkeypatch):  # noqa: F811
    calls = heard(monkeypatch)
    press(open_review(app), "Listen in Tamil")
    assert len(calls) == 4 and app.session_state["player"]["sounds"] == [b"mp3"] * 4
    app.run()
    press(app, "Listen in Tamil")
    assert len(calls) == 4 and app.session_state["player"]["turn"] == 2


def test_one_failed_line_does_not_stop_the_rest(app, monkeypatch):  # noqa: F811
    heard(monkeypatch, fail=(1,))
    press(open_review(app), "Listen in Tamil")
    assert app.session_state["player"]["sounds"] == [b"mp3", None, b"mp3", b"mp3"]
    assert "Sarvam did not answer" not in words(app)


def test_a_voice_that_is_down_is_asked_twice_only(app, monkeypatch):  # noqa: F811
    calls = heard(monkeypatch, fail=range(9))
    press(open_review(app), "Listen in Tamil")
    assert len(calls) == 2 and "player" not in app.session_state
    assert "You can read it on the screen." in words(app)


def test_the_cards_of_the_player_exist():
    from pathlib import Path
    page = Path(player.__file__).with_name("review.py").read_text(encoding="utf-8")
    assert all(f'key="{key}"' in page for _, key in player.CARDS.values())


def test_explore_opens_for_a_new_book(app):  # noqa: F811
    show(app, "Review")
    assert "First, fill the book" in words(app)
    app.session_state["goto"] = "Entries"               # the questions are on Track
    app.run()
    assert not app.exception and any(t.key == "track-text" for t in app.text_input)


def test_no_leak_word_is_left_on_the_page(app):  # noqa: F811
    text = words(open_review(app)).lower()
    assert "leak" not in text and "கசிவு" not in text
