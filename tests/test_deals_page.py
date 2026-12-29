"""The Deals tab and its teaser on the Talk page. No key needed."""
from datetime import date, timedelta

import pytest
from streamlit.testing.v1 import AppTest

from core import db, deals, demo
from ui import draw_deals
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


def test_a_yearly_deal_is_one_line_with_both_prices(book):
    fill(book, TODAY, JIO)
    m, = deals.find(db.load(book), {}, TODAY)
    assert draw_deals.row(m) == "**Jio recharge for one year** *₹950 less* :small[~~₹4,549~~ ₹3,599]"


def test_a_deal_that_does_not_pay_has_no_price_tag(book):
    fill(book, TODAY, RIDE)
    m = deals.match(next(d for d in deals.DEALS if d.key == "uber-one"), db.load(book), TODAY)
    html = draw_deals.head(m)
    assert "It does not pay for you now" in html
    assert "dealoff" in html and "dealbar" not in html and " less" not in html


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


def box(at, start):
    return next(e for e in at.expander if start in e.label)


def inside(block):
    """The words behind one tap."""
    return " ".join(str(getattr(x, "value", None) or x.proto.body)
                    for kind in ("caption", "html") for x in block.get(kind))


def test_tab_for_the_demo(app):  # noqa: F811
    text = words(open_demo(app))
    assert "What can we pay less for?" in text and "Prices to confirm before you pay." in text
    assert text.count("1,639") == 1
    assert [e.label.split("*")[2] for e in app.expander[:2]] == ["Jio recharge for one year",
                                                               "JioHotstar Super"]
    for price in ("₹1,788", "₹1,099", "₹4,549", "₹3,599"):
        assert any(price in e.label for e in app.expander)
    assert not any(e.proto.expanded for e in app.expander)
    assert text.count("not an official page, so check the price") == 3


def test_a_tap_shows_all_of_a_deal(app):  # noqa: F811
    deal = box(open_demo(app), "Jio recharge")
    text = inside(deal)
    for part in ("only if you would keep the old plan", "₹349 each time", "Checked ", "KK World",
                 "not an official page", "no commission", "not a saving until you set it aside",
                 "You do the last step", "1. Open the Jio app"):
        assert part in text, part
    assert [b.label for b in deal.button] == ["I did it", "Not for us"]


def test_deals_that_may_not_pay_are_together(app):  # noqa: F811
    maybe = box(open_demo(app), "May not pay for you (2)")
    text = inside(maybe)
    assert "Swiggy One" in text and "It does not pay for you now" in text and "GrabOn" in text


def test_they_are_open_if_there_is_nothing_else(app):  # noqa: F811
    fill(app.session_state["open_path"], date.today(), RIDE)
    show(app, "Deals")
    assert box(app, "May not pay for you (1)").proto.expanded
    assert "less in a year" not in words(app)


def test_an_opened_deal_comes_first(app):  # noqa: F811
    app.session_state["view"] = "Demo family"
    app.run()
    app.session_state["opened"] = "swiggy-one"
    show(app, "Deals")
    assert box(app, "May not pay").proto.expanded
    assert "Turn off auto-renew" in inside(box(app, "May not pay"))
    app.session_state["opened"] = "jiohotstar-year"
    show(app, "Deals")
    assert "JioHotstar" in app.expander[0].label and app.expander[0].proto.expanded


def test_not_for_us_and_i_did_it(app):  # noqa: F811
    open_demo(app)
    path = app.session_state["open_path"]
    press(app, "Not for us")
    press(app, "I did it")
    assert sorted(a["answer"] for a in db.deal_answers(path).values()) == ["no", "taken"]
    assert "1,639" not in words(app) and "until you set it aside" not in words(app)


def test_the_medicine_warning_needs_no_tap(app):  # noqa: F811
    fill(app.session_state["open_path"], date.today(), MEDICINE)
    text = visible(show(app, "Deals"))
    assert "Ask your doctor" in text and "Not every medicine is in stock" in text
    assert not any("Ask your doctor" in inside(e) for e in app.expander)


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


def test_each_deal_has_its_own_badge():
    from core.deals import DEALS
    from ui import draw_deals
    assert {d.key for d in DEALS} == set(draw_deals.BRANDS)
    assert len({draw_deals.badge(d.key) for d in DEALS}) == len(DEALS)


def test_the_tab_counts_only_waiting_deals():
    from ui import draw_deals
    assert 'content:"2"' in draw_deals.count_on_tab(2)
    assert "content" not in draw_deals.count_on_tab(0)
