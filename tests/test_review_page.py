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

def test_a_repeat_says_what_is_left_out():
    html = draw.leak(LEAK)
    assert "4 times for ₹1,490, without the largest (₹450)." in html
    assert "Usual: ₹735." in html and "<b>₹1,040</b>" in html and "Delivery fees" not in html
    assert "Delivery fees you told me: ₹90." in draw.leak({**LEAK, "fees": 90})


def test_only_a_repeat_leaves_one_out():
    html = draw.leak({**LEAK, "reason": "over usual", "amount": 755})
    assert "without the largest" not in html and "₹1,490 this week. Usual: ₹735." in html


def test_leak_without_usual():
    html = draw.leak({**LEAK, "usual": None})
    assert "None" not in html and "No usual yet" in html


def test_hero_adds_the_leaks_and_sizes_the_drops():
    html = draw.hero([LEAK, {**LEAK, "group": "<b>x", "amount": 260}], "14 Dec to 20 Dec")
    assert "₹1,300" in html and "14 Dec to 20 Dec" in html and "<b>x" not in html
    # a quarter of the money is a quarter of the area, so half of the side
    assert "inline-size:64px" in html and "inline-size:32px" in html
    assert "saving" not in html.lower() and "saved" not in html.lower()


def test_hero_without_leaks():
    html = draw.hero([], "14 Dec to 20 Dec")
    assert "No large leak" in html and "₹" not in html


@pytest.mark.parametrize("value, place", [(4210, "Above"), (3150, "Inside"), (2700, "Inside"),
                                          (2699, "Below"), (0, "Below")])
def test_range_says_where_the_week_falls(value, place):
    html = draw.week_range(value, 2700, 3150)
    assert f"{place} your range this week" in html and "Range: ₹2,700 to ₹3,150" in html
    assert "ticks" not in html and all(0 <= float(x) <= 100 for x in re.findall(r"start:([\d.]+)%", html))


def test_range_of_almost_nothing():
    assert "Inside" in draw.week_range(0, 0, 0)


def test_a_step_that_did_not_work_has_no_coin():
    step = {"group": "Cabs", "before": 500, "after": 100, "status": "lower"}
    assert draw.signals.COIN in draw.last_step(step)
    assert draw.signals.COIN not in draw.last_step({**step, "after": 600, "status": "same"})


@pytest.mark.parametrize("html", [
    draw.leak({**LEAK, "group": "<b>x"}),
    draw.win({"kind": "down", "group": "<b>x", "amount": 5, "now": 1, "usual": 6}),
    draw.last_step({"group": "<b>x", "before": 5, "after": 1, "status": "lower"})])
def test_text_is_escaped(html):
    assert "<b>x" not in html and "&lt;b&gt;x" in html


def test_a_win_is_one_short_line():
    assert "You logged 5 of 7 days." in draw.win({"kind": "days", "days": 5})
    assert "You set aside ₹1,000 for your goal." in draw.win({"kind": "goal", "amount": 1000})


def test_unchecked_step_shows_no_amounts():
    html = draw.last_step({"group": "Cabs", "before": 500, "after": 0, "status": "unknown"})
    assert "Too few days" in html and "₹" not in html


# ---- the page ----

def expander(at, label="See the details"):
    return next(e for e in at.expander if e.label == label)


def test_demo_says_one_thing_first(app):  # noqa: F811
    text = page(demo(app))
    in_order(text, "What leaked ", "₹2,045", "Listen in Tamil", "Shopping was ₹650", "Next week, one time less",
             "Keep this step", "One question for today", "See the details")
    assert "less a year" not in text                    # Deals has its own page
    assert not expander(app).proto.expanded


def test_the_details_follow_the_voice(app):  # noqa: F811
    text = page(demo(app)).split("See the details")[1]
    in_order(text, "Your step worked", "Where money leaked", "Food delivery", "Quick commerce", "Cabs",
             "your range", "Week by week", "All spending", "How the app works this out", "What the voice says")
    assert "₹1,490" in text and "₹735" in text and "₹1,040" in text
    assert "Everything else" in text and "₹490" in text


def test_few_words_before_a_tap(app):  # noqa: F811
    """Without the question card, which other pages own."""
    text = page(demo(app)).split("One question for today")[0]
    text = text[text.index("What leaked"):]
    assert len(re.sub(r"<[^>]*>", " ", text).split()) <= 60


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
    assert "This week is not finished" in text
    assert "Listen in Tamil" not in text and "Keep this step" not in text


def test_running_week_on_a_fixed_day(app, monkeypatch):  # noqa: F811
    friday = MON + timedelta(days=4)
    own(app, monkeypatch, [row(MON + timedelta(days=i), 300) for i in range(4)], friday)
    text = page(app)
    assert "This week is not finished" in text and "₹1,200" in text
    assert "What leaked this week so far?" in text
    assert "Listen in Tamil" not in text and "Keep this step" not in text


def test_week_without_leaks(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(MON + timedelta(days=i), 60, "Groceries", "Milk") for i in range(4)])
    text = page(app)
    assert "What leaked this week?" in text and "No large leak" in text and "Nothing stands out" in text
    assert "Keep this step" not in text and "₹240" in text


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


def test_a_finished_week_is_last_week_on_a_monday(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(MON + timedelta(days=i), 300) for i in range(4)],
        SUNDAY + timedelta(days=1))
    text = page(app)
    assert "What leaked last week?" in text and "this week" not in text.lower()


def test_the_question_shows_in_a_locked_review(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(SUNDAY - timedelta(days=1), 3000, "Other", "Ravi")])
    text = page(app)
    in_order(text, "First, fill the book", "Log an expense", "One question for today", "You paid Ravi")
    press(app, "Skip")
    assert "One question for today" not in page(app)
