"""The Deals tab and its teaser on the Talk page. No key needed."""
from datetime import date, timedelta

import pytest
from streamlit.testing.v1 import AppTest

from core import db, deals, demo
from test_app import app, press, show, words  # noqa: F401

TODAY = date(2026, 12, 26)
HOTSTAR = (5, 149, "JioHotstar", "Entertainment")
JIO = (5, 349, "Jio recharge", "Utilities")
RIDE = (3, 280, "Uber", "Transport")
MEDICINE = (3, 640, "Local shop", "Health")
ORDERS = [(i, 300, "Swiggy", "Restaurants") for i in range(5)]


@pytest.fixture(autouse=True)
def checked_prices(monkeypatch):
    """The tests must not break when the real prices get old."""
    monkeypatch.setattr(deals, "FRESH_DAYS", 100_000)


def fill(path, today, *rows):
    db.add([{"kind": "expense", "spent_on": (today - timedelta(days=ago)).isoformat(),
             "amount": amount, "merchant": shop, "category": category, "member": "A", "note": ""}
            for ago, amount, shop, category in rows], "text", "A", path)


def draw_teaser(path, day):
    from datetime import date

    from ui import deals
    from ui.common import Book
    deals.teaser(Book(path, "token", date.fromisoformat(day), False))


def teaser(path):
    at = AppTest.from_function(draw_teaser, args=(path, TODAY.isoformat()), default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    return at


def nothing(at):
    return not words(at) and not at.main.children


def visible(at):
    """The words that need no tap."""
    import re
    return re.sub(r"<details.*?</details>", "", words(at), flags=re.S)


# ---- the numbers ----

def test_bars_hold_the_two_prices_of_a_year(book):
    fill(book, TODAY, HOTSTAR, JIO)
    for m in deals.find(db.load(book), {}, TODAY):
        (_, now), (_, new) = m.bars
        assert now - new == m.yearly and new == m.deal.price


def test_bars_for_credits_show_the_fee_and_the_credits(book):
    fill(book, TODAY, RIDE)
    m = deals.match(next(d for d in deals.DEALS if d.key == "uber-one"), db.load(book), TODAY)
    assert [v for _, v in m.bars] == [149, 28]


def test_orders_are_counted_and_medicine_has_no_visual(book):
    fill(book, TODAY, *ORDERS, (1, 120, "Swiggy", "Restaurants"), MEDICINE)
    swiggy, medicine = deals.find(db.load(book), {}, TODAY)
    assert swiggy.orders == 5 and not swiggy.bars
    assert not medicine.bars and not medicine.orders


# ---- the teaser ----

def test_teaser_for_the_demo_opens_deals(book):
    demo.build(book, TODAY)
    at = teaser(book)
    text = words(at)
    assert "1,639" in text and "less a year" in text
    assert "2 deals match what you already pay" in text and "confirm before you pay" in text
    at.button[0].click().run()
    assert at.session_state["goto"] == "Deals"


def test_teaser_after_both_yearly_deals_has_no_total(book):
    demo.build(book, TODAY)
    for key in ("jio-year", "jiohotstar-year"):
        db.answer_deal(key, "taken", TODAY, book)
    text = words(teaser(book))
    assert "1,639" not in text and "less a year" not in text
    assert "Swiggy One" in text and "delivery costs you more than" in text


def test_teaser_draws_nothing_for_an_empty_book(book):
    db.load(book)
    assert nothing(teaser(book))


def test_teaser_never_counts_a_deal_that_does_not_pay(book):
    fill(book, TODAY, RIDE)
    assert nothing(teaser(book))
    fill(book, TODAY, HOTSTAR)
    text = words(teaser(book))
    assert "1 deal matches" in text and "689" in text and "Uber" not in text


def test_teaser_draws_nothing_with_old_prices(book, monkeypatch):
    demo.build(book, TODAY)
    monkeypatch.setattr(deals, "FRESH_DAYS", -100_000)
    assert nothing(teaser(book))


def test_teaser_about_medicine_has_the_warning(book):
    fill(book, TODAY, MEDICINE)
    text = words(teaser(book))
    assert "Ask your doctor" in text and "less a year" not in text


def test_teaser_with_an_official_price_needs_no_warning(book):
    fill(book, TODAY, (5, 299, "Amazon Prime", "Entertainment"))
    text = words(teaser(book))
    assert "2,089" in text and "confirm" not in text


# ---- the tab ----

def open_demo(at):
    at.session_state["view"] = "Demo family"
    at.run()
    return show(at, "Deals")


def test_tab_for_the_demo(app):  # noqa: F811
    text = visible(open_demo(app))
    assert "1,639" in text and "This is not a saving until you set it aside." in text
    for label in ("Saves money", "It depends on you", "Not for you now"):
        assert text.count(label) == 1
    for price in ("₹1,788", "₹1,099", "₹4,549", "₹3,599"):
        assert price in text
    assert text.count("not an official page, so check the price") == 3
    assert "Checked " in text and "no commission" in text


def test_an_opened_deal_comes_first(app):  # noqa: F811
    app.session_state["view"] = "Demo family"
    app.run()
    app.session_state["opened"] = "swiggy-one"
    text = visible(show(app, "Deals"))
    assert text.index("Swiggy One") < text.index("JioHotstar Super")
    assert "You do the last step" in text and "Turn off auto-renew" in text


def test_not_for_us_and_i_did_it(app):  # noqa: F811
    open_demo(app)
    path = app.session_state["open_path"]
    press(app, "Not for us")
    press(app, "Prepare it")
    press(app, "I did it")
    assert sorted(a["answer"] for a in db.deal_answers(path).values()) == ["no", "taken"]
    assert "1,639" not in words(app) and "until you set it aside" not in words(app)


def test_the_medicine_warning_needs_no_tap(app):  # noqa: F811
    fill(app.session_state["open_path"], date.today(), MEDICINE)
    text = visible(show(app, "Deals"))
    assert "Ask your doctor" in text and "Not every medicine is in stock" in text


def test_empty_tab_says_how_it_works(app):  # noqa: F811
    text = words(show(app, "Deals"))
    assert "No deal fits your entries" in text and "recharge or a subscription" in text
    assert not any(d.name in text for d in deals.DEALS)
    press(app, "Log an expense")
    assert app.session_state["page"] == "Log"


def test_old_prices_are_not_shown(app, monkeypatch):  # noqa: F811
    monkeypatch.setattr(deals, "FRESH_DAYS", -100_000)
    text = words(open_demo(app))
    assert "1,639" not in text and "wait for a new price check" in text


def test_paid_twice_still_warns(app):  # noqa: F811
    path, today = app.session_state["open_path"], date.today()
    fill(path, today, (1, 149, "JioHotstar", "Entertainment"))
    db.answer_deal("jiohotstar-year", "taken", today - timedelta(days=3), path)
    assert "autopay" in words(show(app, "Deals"))
