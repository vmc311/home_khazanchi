"""The review page: the cards show what the voice says, in the same order."""
import re
from datetime import date, timedelta

import pytest

from core import db, review, speech
from tests.test_app import app, book_path, press, show, words  # noqa: F401
from ui import draw_review as draw

SUNDAY = date(2026, 12, 20)
MON = date(2026, 12, 14)
FOOD = {"group": "Food delivery", "amount": 755, "orders": 4, "week": 1490, "fees": 0, "usual": 735}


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


def test_screen_text_uses_indian_grouping():
    assert "₹1,50,000" in speech.win_text({"kind": "goal", "amount": 150000})
    assert "₹1,50,000 in all" in speech.habit_text({**FOOD, "week": 150000, "usual": None})


def food(*amounts, monday=MON):
    return [row(monday + timedelta(days=i), a) for i, a in enumerate(amounts)]


def week(book, *rows):
    db.add([r for some in rows for r in some], "text", "Asha", book)
    return review.facts(db.load(book), MON, {})


def test_extra_is_this_week_minus_the_usual(book):
    got = week(book, food(200, monday=MON - timedelta(weeks=1)), food(300, monday=MON - timedelta(weeks=2)),
               food(100, 150, 300))
    assert [(x["group"], x["amount"], x["usual"]) for x in got["leaks"]] == [("Food delivery", 300, 250)]
    assert got["often"] == [] and not got["new"] and speech.extra(got) == 300


def test_many_orders_at_the_usual_are_a_habit(book):
    got = week(book, food(300, monday=MON - timedelta(weeks=1)), food(300, monday=MON - timedelta(weeks=2)),
               food(100, 100, 110))
    assert got["leaks"] == [] and speech.extra(got) == 0
    assert speech.habit_text(got["often"][0]) == "3 orders, about your usual"
    assert got["step"]["group"] == "Food delivery"      # still a choice for the next step


def test_a_week_far_below_the_usual_is_no_habit(book):
    got = week(book, food(900, monday=MON - timedelta(weeks=1)), food(900, monday=MON - timedelta(weeks=2)),
               food(100, 100, 100))
    assert got["leaks"] == got["often"] == [] and got["step"] is None


def test_all_groups_are_in_the_total_and_three_are_steps(book):
    kinds = [("Restaurants", "Swiggy"), ("Groceries", "Blinkit"), ("Transport", "Uber"), ("Shopping", "")]
    old = [row(MON - timedelta(weeks=w), 100, c, m) for w in (1, 2) for c, m in kinds]
    got = week(book, old, [row(MON, 300 + i, c, m) for i, (c, m) in enumerate(kinds)])
    assert speech.extra(got) == 806 and len(got["leaks"]) == 4 and len(review.steps(got)) == 3


def test_a_saved_review_from_before_still_loads(book):
    old = {"leaks": [{"group": "Cabs", "amount": 9, "reason": "repeat"}],
           "step": {"group": "Cabs", "before": 630, "value": 315}}
    db.save_review(MON - timedelta(weeks=1), old, "", book)
    step = db.load_step(MON - timedelta(weeks=1), book)
    assert review.facts(db.load(book), MON, {}, previous=step)["last_step"]["before"] == 630


# ---- the drawings ----

def seen(leaks=(), often=(), new=False):
    return {"leaks": list(leaks), "often": list(often), "new": new}


def test_extra_says_both_sides_of_the_sum():
    html = draw.extra(FOOD)
    assert "₹1,490 this week, in 4 orders. Usual: ₹735." in html
    assert "<b>₹755</b>" in html and "Delivery fees" not in html
    assert "Delivery fees you told me: ₹90." in draw.extra({**FOOD, "fees": 90})


def test_hero_adds_the_extra_and_draws_one_scale():
    html = draw.hero(seen([FOOD, {**FOOD, "group": "<b>x", "amount": 260, "week": 745, "usual": 485}]), "14 Dec")
    assert "₹1,015" in html and "more than usual" in html and "<b>x" not in html
    assert "inline-size:49.3%" in html and "inline-size:50.7%" in html      # 735 and 755 of 1,490
    assert "saving" not in html.lower() and "saved" not in html.lower()


def test_hero_without_extra():
    html = draw.hero(seen(), "14 Dec")
    assert "No large extra" in html and "₹" not in html


def test_hero_without_a_usual_week_has_no_extra():
    html = draw.hero(seen(often=[{**FOOD, "usual": None}], new=True), "14 Dec")
    assert "No usual week yet" in html and "4 orders, ₹1,490 in all" in html
    assert "None" not in html and "more than usual" not in html and "extra-bar" not in html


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
    draw.extra({**FOOD, "group": "<b>x"}),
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
    in_order(text, "Extra ", "₹1,740", "Listen in Tamil", "Shopping was ₹650", "week, one time less",
             "Keep this step", "One question for today", "See the details")
    assert "less a year" not in text                    # Deals has its own page
    assert not expander(app).proto.expanded


def test_the_details_follow_the_voice(app):  # noqa: F811
    text = page(demo(app)).split("See the details")[1]
    in_order(text, "Your step worked", "Where the extra is", "Food delivery", "Quick commerce", "Cabs",
             "your range", "Week by week", "All spending", "How the app works this out", "What the voice says")
    assert "₹1,490" in text and "₹735" in text and "₹755" in text
    assert "Everything else" in text and "₹490" in text


def test_few_words_before_a_tap(app):  # noqa: F811
    """Without the question card, which other pages own."""
    text = page(demo(app)).split("One question for today")[0]
    text = text[text.index("Extra "):]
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
    assert "Extra this week so far" in text
    assert "Listen in Tamil" not in text and "Keep this step" not in text


def test_week_without_extra(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(MON + timedelta(days=i - 7 * w), 60, "Groceries", "Milk")
                           for i in range(4) for w in range(3)])
    text = page(app)
    assert "Extra this week" in text and "No large extra" in text and "Nothing stands out" in text
    assert "Keep this step" not in text and "₹240" in text


def test_a_planned_monthly_payment_is_not_extra(book):
    db.save_recurring({"freq": "monthly", "day": MON.day, "start": MON.isoformat(), "active": True,
                       "entry": {"kind": "expense", "amount": 499, "category": "Entertainment",
                                 "merchant": "Films", "member": "Asha"}}, book)
    db.run_recurring(SUNDAY, book)
    got = week(book, *(food(300, monday=MON - timedelta(weeks=w)) for w in (0, 1, 2)))
    assert got["leaks"] == [] and got["group_total"] == 799


def test_first_week_leak_has_no_usual(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(MON + timedelta(days=i), a) for i, a in enumerate((300, 400, 500, 200))])
    text = page(app)
    assert "No usual week yet" in text and "4 orders, ₹1,400 in all" in text and "more than usual" not in text and "None" not in text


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
    assert "Extra last week" in text and "This week, one time less" in text and "Extra this week" not in text


def test_the_question_shows_in_a_locked_review(app, monkeypatch):  # noqa: F811
    own(app, monkeypatch, [row(SUNDAY - timedelta(days=1), 3000, "Other", "Ravi")])
    text = page(app)
    in_order(text, "First, fill the book", "Log an expense", "One question for today", "You paid Ravi")
    press(app, "Skip")
    assert "One question for today" not in page(app)
