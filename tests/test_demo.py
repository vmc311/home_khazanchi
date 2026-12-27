"""The demo family has a past to explore, and it changes nothing that the other pages show."""
from datetime import date, timedelta

import pandas as pd
import pytest

from core import asker, db, deals, demo, ledger, review

SUNDAY = date(2026, 12, 27)
WEEK = [SUNDAY - timedelta(days=i) for i in range(7)]
EDGES = [date(2027, 1, 1), date(2028, 2, 29), date(2027, 3, 31), date(2026, 12, 1),
         date(2026, 12, 2)]
FIELDS = ["spent_on", "amount", "category", "merchant", "note", "member", "kind",
          "account_id", "to_account_id", "recurring_id"]


def pages(path, today):
    """What Review, Entries, Deals and the daily question work out for this week and month."""
    demo._ready.cache_clear()
    demo.build(path, today)
    entries = db.load_entries(path)
    spent, accounts = db.expenses_of(entries), db.accounts(path)
    out = {"month": ledger.month_of(entries, f"{today:%Y-%m}")[FIELDS].astype(str).values.tolist(),
           "weeks": entries[entries.spent_on >= demo.first_week(today).isoformat()][
               FIELDS].astype(str).values.tolist(),
           "balances": ledger.balances(entries, accounts),
           "deals": deals.find(spent, {}, today), "goal": db.goal_moves(path),
           "bills": ledger.upcoming(db.recurring(path), today),
           "question": asker.next_question(entries, spent, [], [], db.recurring(path), today,
                                           demo.FAMILY["members"])}
    for monday in {review.review_week(today), review.monday_of(today)}:
        out[f"review {monday}"] = review.facts(
            spent, monday, demo.FAMILY, db.quiet_days(path), db.goal_moves(path),
            db.load_step(monday - timedelta(weeks=1), path))
        out[f"coins {monday}"] = review.last_weeks(review.tag(spent), monday)
    for who in demo.FAMILY["members"]:
        mine = entries[(entries.member == who) & (entries.kind == "expense")
                       & entries.recurring_id.isna()].sort_values("id")
        out[f"last account of {who}"] = int(mine.account_id.iloc[-1])
    return out


@pytest.fixture(autouse=True)
def fresh():
    yield
    demo._ready.cache_clear()               # a book without the past must not reach another test


@pytest.mark.parametrize("today", [*WEEK, *EDGES], ids=str)
def test_the_past_changes_no_page_of_today(book, today, monkeypatch):
    now = pages(book, today)
    monkeypatch.setattr(demo, "MONTHS", 0)
    assert pages(book, today) == now


def test_the_known_figures_stay(book):
    got = pages(book, SUNDAY)
    spent = db.load(book)
    assert ledger.month_of(spent, "2026-12").amount.sum() == 45717
    week = review.in_week(review.tag(spent), date(2026, 12, 21)).groupby("group").amount.sum()
    assert (week["Food delivery"], week["Quick commerce"], week["Cabs"]) == (1490, 890, 630)
    assert sorted(got["balances"].values()) == [-4420, 2550, 80473]


@pytest.mark.parametrize("today", [SUNDAY, *EDGES, date(2026, 11, 20)], ids=str)
def test_each_month_is_plausible(book, today):
    demo.build(book, today)
    entries, accounts = db.load_entries(book), db.accounts(book)
    past = entries[entries.spent_on < f"{today:%Y-%m}"]
    months = past.groupby(past.spent_on.str[:7])
    assert list(months.groups) == [ledger.shift(f"{today:%Y-%m}", -n) for n in range(6, 0, -1)]
    for name, month in months:
        spent = month[month.kind == "expense"]
        assert 40_000 <= spent.amount.sum() <= 80_000 and 35 <= len(spent) <= 70, name
        for once in ("House rent", "Scooter EMI", "Jio recharge", "JioHotstar", "Internet"):
            assert (month.merchant == once).sum() == 1, (name, once)
        assert (month.category == "Salary").sum() == 1
    assert entries.spent_on.max() <= today.isoformat()
    assert all(a["opening"] >= 0 for a in accounts)


def test_nothing_is_there_twice(book):
    demo.build(book, SUNDAY)
    assert db.run_recurring(SUNDAY, book) == 0
    entries = db.load_entries(book)
    same = entries[entries.recurring_id.isna()].duplicated(
        ["spent_on", "amount", "merchant", "member", "kind", "note"])
    assert not same.any()


def test_the_stories_are_there(book):
    demo.build(book, SUNDAY)
    spent = db.load(book)
    spent["month"] = spent.spent_on.str[:7]
    swiggy = spent[spent.merchant == "Swiggy"].groupby("month").amount.sum()
    assert swiggy.is_monotonic_increasing and swiggy.iloc[-1] > 4 * swiggy.iloc[0]
    table = spent.pivot_table(index="month", columns="category", values="amount", aggfunc="sum",
                              fill_value=0)
    assert table.Shopping.idxmax() == "2026-11"             # Deepavali is on 8 November 2026
    assert table.Health.idxmax() == "2026-08" and table.Education.idxmax() == "2026-06"
    who = {m: set(rows.merchant) for m, rows in spent.groupby("member")}
    assert "Chittu Textiles" in who["Asha"] - who["Rahul"]
    assert "Pixel Corner" in who["Rahul"] - who["Asha"]


def test_the_festival_follows_its_date(book):
    demo.build(book, date(2028, 2, 29))                     # Deepavali was on 29 October 2027
    shops = db.load(book)
    day = shops[shops.merchant == "Rocket Crackers"].spent_on
    assert day.tolist() == ["2027-10-26"]


def test_each_build_is_the_same(tmp_path):
    books = []
    for name in "ab":
        demo._ready.cache_clear()
        demo.build(str(tmp_path / name), SUNDAY)
        books.append(db.load_entries(str(tmp_path / name)))
    pd.testing.assert_frame_equal(*books)
