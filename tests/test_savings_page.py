"""The Savings tab: the overview, its three pages, and what they draw."""
from datetime import date, timedelta

import pytest

from core import db, plan, savings, store
from test_app import app, book_path, field, press, show, words  # noqa: F401
from ui import draw_savings

TODAY = date(2026, 12, 26)
GOAL = {"name": "School fund", "target": 60000, "saved": 12000, "months": 24}


def thing(kind, low, high=None, **more):
    return {"kind": kind, "name": "", "holder": "Joint", "low": low, "high": high or low,
            "monthly": None, "ends_on": None, "said_on": TODAY.isoformat(), **more}


def on(days, start=TODAY):
    return (start + timedelta(days=days)).isoformat()


def hold(at, *things):
    for h in things:
        db.save_holding(h, book_path(at))


def with_goal(at, **more):
    store.save_profile({"members": ["Asha", "Rahul"], "goal": {**GOAL, **more}}, book_path(at))


def demo(at):
    at.session_state["view"] = "Demo family"
    at.run()
    assert not at.exception, at.exception
    return at


def labels(at):
    return [b.label for b in at.button]


# ---- sums ----

def test_what_is_left_for_the_goal():
    assert plan.goal_left(GOAL, [{"amount": 8000}]) == 40000
    assert plan.goal_left(GOAL, [{"amount": 90000}]) == 0


def test_a_share_of_a_range_is_a_range():
    parts = [("Gold", 300, 500), ("Bank and cash", 100, 100)]
    assert savings.share(parts, 0) == (300 / 400, 500 / 600)
    assert savings.share(parts, 1) == (100 / 600, 100 / 400)
    assert savings.share([("Shares", 0, 500)], 0) == (1, 1)


def test_dates_come_in_order_with_the_passed_ones_apart():
    held = [thing("Home loan", 900000, ends_on=on(4000)),
            thing("Fixed deposit", 200000, name="FD", ends_on=on(24)),
            thing("Health insurance", 500000, ends_on=on(0)),
            thing("Chit fund", 5000, ends_on=on(-3)), thing("Gold", 5000)]
    passed, coming = savings.dates(held, TODAY)
    assert [d.words for d in coming] == [
        "must be renewed today", "matures in 24 days", "ends in about 11 years"]
    assert coming[1].name == "FD" and coming[0].name == "Health insurance"
    assert [d.words for d in passed] == ["had its date 3 days ago"]
    assert savings.dates([thing("Shares", 5, ends_on=on(100))], TODAY)[1][0].words == (
        "matures in about 3 months")


def test_months_of_needs_only_if_known():
    pic = savings.picture([], [{"id": 1, "kind": "bank"}], {1: 50000})
    assert savings.months_covered(pic, 20000) == 2.5
    assert savings.months_covered(pic, None) is None
    assert savings.months_covered(savings.Picture(), 20000) is None


# ---- drawings ----

def test_a_range_is_solid_up_to_low_and_striped_up_to_high():
    got = draw_savings.bar(200, 500, 1000)
    assert "inline-size:20.0%" in got and "inline-size:30.0%" in got and "maybe" in got
    assert "maybe" not in draw_savings.bar(500, 500, 1000)
    assert "sure" not in draw_savings.bar(0, 500, 1000)
    assert "sure" not in draw_savings.bar(0, 0, 0)


def test_own_and_owe_share_one_scale():
    got = draw_savings.own_and_owe(savings.Picture((100000, 100000), (400000, 400000)))
    assert "inline-size:25.0%" in got and "inline-size:100.0%" in got
    assert "₹1,00,000" in got and "₹4,00,000" in got


def test_names_are_escaped_in_the_drawings():
    bad = "<b>x</b>"
    _, coming = savings.dates([thing("Shares", 5, name=bad, ends_on=on(9))], TODAY)
    assert bad not in draw_savings.date_rows(coming) + draw_savings.next_date(coming[0])
    assert bad not in draw_savings.places([(bad, 1, 2)])


def test_months_are_cells_with_a_part_filled():
    got = draw_savings.months(2.5)
    assert got.count("<i") == 6 and "--f:50%" in got
    assert draw_savings.months(40).count("<i") == 12


# ---- the overview ----

def test_new_family_sees_what_comes_next(app):  # noqa: F811
    show(app, "Goal")
    text = words(app)
    assert "How are we doing?" in text and "Choose one goal" in text
    assert "A range is enough" in text and "No date to watch yet" in text
    assert "I set aside (₹)" not in [n.label for n in app.number_input]
    assert "₹0" not in text and "Back to overview" not in labels(app)
    press(app, "Add what we own or owe")
    assert "Tell Khazanchi" in labels(app) and "Back to overview" in labels(app)


def test_overview_with_only_a_goal(app):  # noqa: F811
    with_goal(app, name="*Trip* <b>")
    show(app, "Goal")
    text = words(app)
    assert "₹12,000 of ₹60,000" in text and "₹2,000 needed each month" in text
    assert "*Trip* &lt;b&gt;" in text and "<b>" not in text.replace("<b>₹", "") and "A range is enough" in text
    field(app.number_input, "I set aside (₹)").set_value(3000)
    press(app, "Record it")
    assert "₹15,000 of ₹60,000" in words(app) and "Open goal" in labels(app)


def test_a_reached_goal_asks_for_nothing(app):  # noqa: F811
    with_goal(app, saved=70000)
    text = words(show(app, "Goal"))
    assert "The full amount is set aside" in text and "needed each month" not in text


def test_overview_with_only_a_loan(app):  # noqa: F811
    hold(app, thing("Gold loan", 50000))
    text = words(show(app, "Goal"))
    assert "We owe" in text and "₹50,000" in text
    assert "−" not in text and "What stays" not in text
    assert "Nothing added yet" in words(press(app, "Savings and loans"))


def test_ranges_and_a_negative_remainder(app):  # noqa: F811
    hold(app, thing("Gold", 100000, 300000), thing("Home loan", 900000))
    text = words(show(app, "Goal"))
    assert "What stays after all loans" in text and "−₹8 lakh to −₹6 lakh" in text
    text = words(press(app, "Savings and loans"))
    assert "−₹8 lakh to −₹6 lakh" in text and "₹1 lakh to ₹3 lakh" in text and "Striped" in text


def test_a_passed_date_is_not_hidden(app):  # noqa: F811
    hold(app, thing("Fixed deposit", 5000, name="Old FD", ends_on=on(-9, date.today())))
    assert "Old FD had its date" in words(show(app, "Goal"))
    assert "Old FD" in words(press(app, "All dates"))


def test_demo_overview_and_pages(app):  # noqa: F811
    show(demo(app), "Goal")
    text = words(app)
    assert "School fund" in text and "₹14,000 of ₹60,000" in text
    assert "Post office FD matures in" in text and "What stays after all loans" in text
    # one net figure: the two sides and the months come after a tap
    assert "We own" not in text and "usual needs" not in text and text.count("₹14,000") == 1
    press(app, "All dates")
    text = words(app)
    assert "Family cover" in text and "must be renewed" in text and "Usual needs in a month" in text
    press(app, "Back to overview")
    press(app, "Savings and loans")
    text = words(app)
    assert "We own" in text and "Striped" in text and "Family jewels" in text and "does not say where to invest" in text
    assert {"Hear it in Tamil", "Tell Khazanchi", "Fill in by hand"} <= set(labels(app))
    order = labels(app)
    assert order.index("Hear it in Tamil") < order.index("Tell Khazanchi")


# ---- opening and going back ----

@pytest.mark.parametrize("part, there", [("Goal", "This app does not move money"),
                                         ("Savings", "What stays after all loans")])
def test_open_stay_and_go_back(app, part, there):  # noqa: F811
    demo(app)
    app.session_state["goto_save"] = part
    show(app, "Goal")
    for _ in range(3):                                  # a rerun keeps the page
        app.run()
        assert there in words(app) and "Back to overview" in labels(app)
    press(app, "Back to overview")
    app.run()
    assert "Open goal" in labels(app) and "Back to overview" not in labels(app)


def test_the_tab_opens_the_overview_again(app):  # noqa: F811
    show(demo(app), "Goal")
    press(app, "Savings and loans")
    app.session_state["page"] = "Deals"                 # a tap on the bar
    app.run()
    app.session_state["page"] = "Goal"
    app.run()
    assert "Open goal" in labels(app) and "Back to overview" not in labels(app)


def test_the_edit_keeps_the_page_open(app):  # noqa: F811
    hold(app, thing("Gold", 100000, name="*Chain*"))
    show(app, "Goal")
    press(app, "Savings and loans")
    next(b for b in app.button if (b.key or "").startswith("holding-")).click().run()
    field(app.number_input, "Value now (₹)").set_value(250000.0)
    press(app, "Save")
    assert db.holdings(book_path(app))[0]["high"] == 250000
    assert "Back to overview" in labels(app) and r"\*Chain\*" in words(app)
