"""Checked deals and the savings page. No key needed."""
import json
from dataclasses import replace
from datetime import date, timedelta

import pytest

from core import db, deals, demo, savings
from test_app import app, field, press, show, words  # noqa: F401
from ui import live

TODAY = date(2026, 12, 26)
DEAL = {d.key: d for d in deals.DEALS}


def book_of(path, *rows):
    """rows: (days ago, amount, shop, category)."""
    db.add([{"kind": "expense", "spent_on": (TODAY - timedelta(days=ago)).isoformat(),
             "amount": amount, "merchant": shop, "category": category, "member": "A", "note": ""}
            for ago, amount, shop, category in rows], "text", "A", path)
    return db.load(path)


# ---- deals ----

def test_yearly_plan_sum(book):
    got = deals.match(DEAL["jiohotstar-year"],
                      book_of(book, (5, 149, "JioHotstar", "Entertainment")), TODAY)
    assert got.verdict == "saves" and got.yearly == 149 * 12 - 1099 == 689
    assert "8 payments or more" in " ".join(got.facts)


def test_a_28_day_pack_counts_13_times_a_year(book):
    got = deals.match(DEAL["jio-year"], book_of(book, (5, 349, "Jio recharge", "Utilities")), TODAY)
    assert got.yearly == round(349 * 365 / 28) - 3599 == 950


def test_another_plan_or_an_old_payment_gives_no_deal(book):
    df = book_of(book, (5, 199, "Jio recharge", "Utilities"), (60, 349, "Jio", "Utilities"))
    assert deals.match(DEAL["jio-year"], df, TODAY) is None


def test_a_deal_that_does_not_pay_says_so(book):
    df = book_of(book, (3, 280, "Uber", "Transport"), (9, 560, "uber auto", "Transport"))
    got = deals.match(DEAL["uber-one"], df, TODAY)
    assert got.verdict == "costs" and "₹84" in " ".join(got.facts) and "₹1,490" in got.facts[-1]
    many = book_of(book, (2, 3000, "Uber", "Transport"))
    assert deals.match(DEAL["uber-one"], many, TODAY).verdict == "depends"


def test_orders_use_the_price_that_the_family_sees(book):
    df = book_of(book, *[(i, 300, "Swiggy", "Restaurants") for i in range(5)],
                 (1, 120, "Swiggy", "Restaurants"))
    assert "₹20" in deals.match(DEAL["swiggy-one"], df, TODAY).headline       # 299 / 3 / 5
    assert "₹10" in deals.match(DEAL["swiggy-one"], df, TODAY, 149).headline


def test_medicine_has_no_guess_and_a_warning(book):
    got = deals.match(DEAL["jan-aushadhi"], book_of(book, (3, 640, "Shop", "Health")), TODAY)
    assert got.verdict == "info" and got.yearly == 0
    assert any("doctor" in x for x in got.deal.fine_print)


def test_an_old_price_is_not_shown(book):
    df = book_of(book, (0, 149, "JioHotstar", "Entertainment"))
    later = TODAY + timedelta(days=deals.FRESH_DAYS + 1)
    assert deals.find(df, {}, TODAY) and not deals.find(df, {}, later)
    assert deals.stale(later) == len(deals.DEALS)


def test_answers_hide_a_deal(book):
    df = book_of(book, (0, 149, "JioHotstar", "Entertainment"))
    db.answer_deal("jiohotstar-year", "no", TODAY, book)
    assert not deals.find(df, db.deal_answers(book), TODAY)
    late = TODAY + timedelta(days=deals.QUIET_DAYS)
    fresh = [replace(d, checked=late) for d in deals.DEALS]
    df.loc[:, "spent_on"] = late.isoformat()
    assert deals.find(df, db.deal_answers(book), late, deals=fresh)


def test_warns_if_the_old_payment_comes_again(book):
    db.answer_deal("jiohotstar-year", "taken", TODAY - timedelta(days=10), book)
    df = book_of(book, (20, 149, "JioHotstar", "Entertainment"))
    assert not deals.paid_twice(df, db.deal_answers(book), TODAY)
    df = book_of(book, (2, 149, "JioHotstar", "Entertainment"))
    assert "autopay" in deals.paid_twice(df, db.deal_answers(book), TODAY)[0]


@pytest.mark.parametrize("deal", deals.DEALS, ids=lambda d: d.key)
def test_each_deal_has_a_source(deal):
    assert deal.source and deal.source_url.startswith("https://") and deal.steps
    assert deal.open_url.startswith("https://") and deal.checked <= TODAY


def test_deal_for_a_question():
    assert deals.about("swiggy one", "", TODAY).key == "swiggy-one"
    assert deals.about("headphones", "Croma", TODAY) is None
    assert deals.about("medicine", "", TODAY) is None


# ---- savings ----

def thing(kind, low, high=None, **more):
    return {"kind": kind, "name": "", "low": low, "high": high or low, "monthly": None,
            "ends_on": None, "said_on": TODAY.isoformat(), **more}


def test_ranges_and_accounts_add_up():
    accounts = [{"id": 1, "kind": "bank"}, {"id": 2, "kind": "card"}]
    pic = savings.picture([thing("Gold", 300000, 500000), thing("Gold loan", 50000),
                           thing("Health insurance", 500000)], accounts, {1: 40000, 2: -2500})
    assert pic.own == (340000, 540000) and pic.owe == (52500, 52500)    # insurance is not money
    assert pic.left == (287500, 487500) and not pic.exact and pic.ready == 40000


def test_below_a_range_counts_from_zero():
    assert savings.picture([thing("Shares", 1, 50000)], [], {}).own == (0, 50000)
    assert savings.range_text(1, 50000) == "Below ₹50,000"
    assert savings.range_text(100000, 2500000) == "₹1 lakh to ₹25 lakh"


def test_facts_come_in_order_and_give_no_advice(book):
    df = book_of(book, (59, 100, "Milk", "Groceries"), (1, 59900, "Rent", "Rent"))
    needs = savings.needs_each_month(df, TODAY)
    assert needs == pytest.approx(60000 / 60 * 365 / 12)
    held = [thing("Fixed deposit", 100000, ends_on=(TODAY + timedelta(days=5)).isoformat()),
            thing("Home loan", 900000, monthly=9000.0),
            thing("Shares", 10, said_on="2026-01-01")]
    pic = savings.picture(held, [{"id": 1, "kind": "cash"}], {1: needs * 2})
    got = savings.facts(pic, held, needs, TODAY)
    assert len(got) == 3 and "in 5 days" in got[0] and "2.0 months" in got[1] and "₹9,000" in got[2]
    assert not any(w in " ".join(got).lower() for w in ("invest", "should", "better", "return"))


def test_a_new_book_makes_no_claim_about_months(book):
    assert savings.needs_each_month(book_of(book, (5, 500, "Milk", "Groceries")), TODAY) is None


def test_tamil_script_has_words_only():
    for held in ([thing("Property", 12_500_000)], [thing("Gold", 3000, 5000)],
                 [thing("Home loan", 900000)]):
        text = savings.script(savings.picture(held, [], {}))
        assert not any(c.isdigit() or c in "₹-−" for c in text)
    assert "கோடி" in savings.tamil_rupees(12_500_000)


def reply(*items):
    return json.dumps({"items": list(items)})


def test_clean_drops_guesses_and_numbers_of_accounts():
    item = {"kind": "Gold", "name": "policy 123456789", "amount": 700000, "monthly": 0}
    got = savings.clean(reply(item), "gold irukku")
    assert got.items == [{"kind": "Gold", "name": "", "amount": None, "monthly": None}]
    assert savings.clean(reply(item), "gold 7 latcham").items[0]["amount"] == 700000


@pytest.mark.parametrize("raw", ["", "no", "[]", '{"items": 3}', '{"items": [{"kind": "Boat"}]}'])
def test_broken_reply_fails(raw):
    assert savings.clean(raw, "FD 5000").status == "failed"


def test_nothing_said():
    assert savings.clean('{"items": []}', "hello").status == "none"


def test_an_older_book_gets_the_new_tables(book):
    db.add_quiet_day(TODAY, "A", book)
    from contextlib import closing
    with closing(db.connect(book)) as con:
        con.execute("DROP TABLE holdings")
        con.execute("DROP TABLE deal_answers")
        now = con.execute("PRAGMA user_version").fetchone()[0]
        con.execute(f"PRAGMA user_version = {now - 1}")
        con.commit()
    assert db.holdings(book) == [] and db.deal_answers(book) == {}
    assert TODAY.isoformat() in db.quiet_days(book)


# ---- screens ----

def part(at, name):
    if name == "Deals":
        return show(at, "Deals")
    at.session_state["goto_save"] = name
    return show(at, "Goal")


def test_savings_by_voice_words(app, monkeypatch):  # noqa: F811
    monkeypatch.setattr(savings, "parse_savings", lambda text: savings.Talk(
        [{"kind": "Fixed deposit", "name": "", "amount": 200000.0, "monthly": None},
         {"kind": "Gold loan", "name": "", "amount": None, "monthly": None}], "ok"))
    part(app, "Savings")
    field(app.text_input, "Or type it").set_value("FD 2 latcham, gold loan").run()
    press(app, "Tell Khazanchi")
    press(app, "Save 2 lines")
    path = app.session_state["open_path"]
    assert "Fill in each amount" in words(app) and not db.holdings(path)
    next(n for n in app.number_input if n.label == "Still to pay (₹)").set_value(50000)
    press(app, "Save 2 lines")
    assert [h["high"] for h in db.holdings(path)] == [200000, 50000]
    assert "1,50,000" in words(app)


def test_savings_by_hand_with_a_range(app):  # noqa: F811
    part(app, "Savings")
    press(app, "Fill in by hand")
    next(c for c in app.get("button_group") if c.label == "Amount as").set_value("Range").run()
    field(app.selectbox, "Value now").select_index(3).run()
    press(app, "Save")
    h = db.holdings(app.session_state["open_path"])[0]
    assert (h["low"], h["high"]) == savings.RANGES[3]


def test_demo_deals(app):  # noqa: F811
    app.session_state["view"] = "Demo family"
    app.run()
    part(app, "Savings")
    assert "What stays after all loans" in words(app)
    part(app, "Deals")
    text = words(app)
    if not deals.stale(date.today()):
        assert "1,639" in text and "It does not pay for you now" in text
        next(b for b in app.button if b.key == "did-jio-year").click().run()
        assert "1,639" not in words(app)
        press(app, "Show it again")
        assert "1,639" in words(app)


def test_empty_book_has_no_deal(app):  # noqa: F811
    part(app, "Deals")
    assert "No deal fits your entries" in words(app)


def test_demo_holdings_are_valid(book):
    demo.build(book, TODAY)
    assert all(h["kind"] in savings.SIDE_OF for h in db.holdings(book))


def test_live_scenario_for_savings_exists():
    assert any(s.job == "wealth" for s in live.SCENARIOS)
