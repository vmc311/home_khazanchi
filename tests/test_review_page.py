"""The review page: the cards show what the voice says, in the same order."""
import re
from datetime import date, timedelta

import pytest

from core import db, review, speech
from tests.test_app import app, book_path, press, show, words  # noqa: F401
from ui import draw_review as draw

SUNDAY = date(2026, 12, 20)
MON = date(2026, 12, 14)
LEAK = {"group": "Food delivery", "amount": 1040, "reason": "repeat", "orders": 4,
        "week": 1490, "fees": 0, "usual": 735}


def row(day, amount, category="Restaurants", merchant="Swiggy", member="Asha"):
    return {"spent_on": day.isoformat(), "amount": amount, "category": category,
            "merchant": merchant, "note": "", "member": member}


def demo(at):
    at.session_state["view"] = "Demo family"
    at.run()
    return show(at, "Review")


def own(at, monkeypatch, rows, today=SUNDAY):
    """The review of a book with these rows, on a fixed day."""
    real = review.review_week
    monkeypatch.setattr(review, "review_week", lambda _: real(today))
    from ui import common
    build = common.Book.__post_init__

    def fixed(self):
        self.today = today
        build(self)
    monkeypatch.setattr(common.Book, "__post_init__", fixed)
    db.add(rows, "text", "Asha", book_path(at))
    return show(at, "Review")


def page(at):
    """The text of the page from top to bottom."""
    def walk(block):
        for child in block.children.values():
            if hasattr(child, "children"):
                yield str(getattr(child, "label", "") or "")
                yield from walk(child)
            else:
                yield str(getattr(child, "label", "") or getattr(child, "value", "")
                          or getattr(child.proto, "body", ""))
    return "\n".join(x for x in walk(at.main) if "<style>" not in x)


def in_order(text, *parts):
    places = [text.index(p) for p in parts]
    assert places == sorted(places), dict(zip(parts, places))


def numbers(text):
    return re.findall(r'class="say-n"[^>]*>(\d+)<', text)


# ---- the rules ----

def test_a_fall_keeps_both_amounts(book):
    db.add([row(MON - timedelta(weeks=w), 800, "Shopping", "") for w in (1, 2, 3)]
           + [row(MON + timedelta(days=i), 50, "Shopping", "") for i in range(4)], "text", "Asha", book)
    got = review.facts(db.load(book), MON, {})
    assert got["win"] == {"kind": "down", "group": "Shopping", "amount": 600, "now": 200, "usual": 800}


def test_repeat_text_explains_the_amount():
    text = speech.leak_text(LEAK)
    assert "4 times" in text and "₹1,490" in text and "₹450" in text and "₹1,040" in text


def test_screen_text_uses_indian_grouping():
    assert "₹1,50,000" in speech.win_text({"kind": "goal", "amount": 150000})
    assert "₹1,50,000" in speech.leak_text(
        {**LEAK, "reason": "over usual", "amount": 150000, "usual": 0})


# ---- the drawings ----

def test_bars_share_one_scale():
    html = draw.leak(LEAK, 1490)
    assert "inline-size:100.0%" in html and "inline-size:49.3%" in html
    assert "₹1,490" in html and "₹735" in html and "₹1,040" in html
    assert html.count('class="on"') == 4


def test_leak_without_usual_has_no_empty_bar():
    html = draw.leak({**LEAK, "usual": None}, 1490)
    assert "None" not in html and html.count("inline-size:") == 1
    assert "No usual yet" in html


def test_marks_only_explain_a_repeat():
    assert "say-marks" not in draw.leak({**LEAK, "reason": "over usual"}, 1490)


@pytest.mark.parametrize("html", [
    draw.leak({**LEAK, "group": "<b>x"}, 1490),
    draw.win({"kind": "down", "group": "<b>x", "amount": 5, "now": 1, "usual": 6}),
    draw.last_step({"group": "<b>x", "before": 5, "after": 1, "status": "lower"})])
def test_text_is_escaped(html):
    assert "<b>x" not in html and "&lt;b&gt;x" in html


def test_days_and_goal_wins():
    assert draw.win({"kind": "days", "days": 5}).count('class="on"') == 5
    html = draw.win({"kind": "goal", "amount": 1000}, goal=(14000, 60000))
    assert "₹14,000" in html and "₹60,000" in html and "ticks" in html
    assert "ticks" not in draw.win({"kind": "goal", "amount": 1000})


def test_unchecked_step_shows_no_amounts():
    html = draw.last_step({"group": "Cabs", "before": 500, "after": 0, "status": "unknown"})
    assert "Too few days" in html and "₹" not in html


# ---- the page ----

def test_demo_cards_follow_the_voice(app):  # noqa: F811
    text = page(demo(app))
    in_order(text, "in total this week", "Listen in Tamil", "Shopping was ₹650", "Your step worked",
             "Where money leaked", "Food delivery", "Quick commerce", "Cabs",
             "One step for next week", "Keep this step", "See the deals", "Week by week",
             "Weekly range", "How does the app work this out?")
    assert numbers(text) == ["1", "2", "3", "4", "5", "6"]
    assert "₹1,490" in text and "₹735" in text and "₹1,040" in text


def test_running_week_has_no_voice_and_no_step(app):  # noqa: F811
    demo(app)
    control = next((c for c in app.get("button_group") if len(c.options) == 2
                    and "This week so far" in str(c.options)), None)
    if control is None:
        pytest.skip("the running week has no entries today")
    own_week = review.monday_of(date.today())
    control.set_value(own_week).run()
    assert not app.exception, app.exception
    text = page(app)
    assert "This week is not finished" in text and numbers(text) == []
    assert "Listen in Tamil" not in text and "Keep this step" not in text


def test_running_week_on_a_fixed_day(app, monkeypatch):  # noqa: F811
    friday = MON + timedelta(days=4)
    own(app, monkeypatch, [row(MON + timedelta(days=i), 300) for i in range(4)], friday)
    text = page(app)
    assert "This week is not finished" in text and "₹1,200" in text
    assert "Listen in Tamil" not in text and "Keep this step" not in text
    assert numbers(text) == []


def test_week_without_leaks(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(MON + timedelta(days=i), 60, "Groceries", "Milk") for i in range(4)])
    text = page(app)
    assert "No large leak this week" in text and "Keep this step" not in text
    assert numbers(text) == ["1", "2"] and "₹240" in text


def test_first_week_leak_has_no_usual(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(MON + timedelta(days=i), a) for i, a in enumerate((300, 400, 500, 200))])
    text = page(app)
    assert "No usual yet" in text and "₹900" in text and "None" not in text


def test_partial_week(app, monkeypatch):  # noqa: F811
    old = [row(MON - timedelta(days=7 - i), 60, "Groceries", "Milk") for i in range(4)]
    own(app, monkeypatch, [*old, row(MON, 60, "Groceries", "Milk")])
    text = page(app)
    assert "This review is partial" in text and "You logged 1 of 7 days" in text
    assert "Listen in Tamil" in text


def test_shop_and_member_text_cannot_become_html(app, monkeypatch):  # noqa: F811
    bad = "<img src=x onerror=alert(1)>"
    own(app, monkeypatch, [row(MON + timedelta(days=i), 400, "Shopping", bad, bad) for i in range(4)])
    assert bad not in words(app)


def test_the_step_is_saved(app):  # noqa: F811
    press(demo(app), "Keep this step")
    assert "Saved: Food delivery. The next review checks it." in page(app)
