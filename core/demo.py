"""Made-up data for the demo family. Every name and amount is invented."""
import os
import random
import tempfile
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from core import db, ledger, review, store

FAMILY = {
    "space": "Asha and Rahul", "members": ["Asha", "Rahul"], "cut": 15,
    "goal": {"name": "School fund", "target": 60000, "saved": 12000, "months": 24},
    "moment": "After the baby sleeps",
    "budgets": {"Restaurants": 8000, "Groceries": 6000, "Shopping": 10000, "Transport": 5000},
}
# sentences that a visitor can tap on the Talk page
SAY = ("auto ku 80, Swiggy la 450", "headphones 4000 rupees, vaangalama?",
       "Paid 650 at the medical store", "paal 60, kaaikari 250, petrol 500")
ACCOUNTS = [("Family bank", "bank", "Asha", 40000), ("Credit card", "card", "Rahul", 0),
            ("Cash", "cash", "Joint", 3000)]
# kind, name, holder, lowest and highest value, each month, days until it ends
HOLDINGS = [("Fixed deposit", "Post office FD", "Asha", 200000, 200000, None, 24),
            ("Gold", "Family jewels", "Asha", 300000, 500000, None, None),
            ("PF or PPF", "Office PF", "Rahul", 240000, 240000, None, None),
            ("Vehicle loan", "Scooter loan", "Rahul", 78000, 78000, 6500, None),
            ("Health insurance", "Family cover", "Joint", 500000, 500000, None, 95)]

F, Q, C = "Restaurants", "Groceries", "Transport"
# One list for each week, oldest first: (weekday 0-6, amount, category, shop, member)
WEEKS = [
    [(0, 320, F, "Swiggy", "Rahul"), (4, 410, F, "Zomato", "Asha"),
     (2, 210, Q, "Blinkit", "Asha"), (5, 260, Q, "Zepto", "Asha"), (3, 180, C, "Uber", "Rahul"),
     (5, 900, "Shopping", "Local store", "Asha"), (6, 850, F, "Cafe Lane", "Rahul")],
    [(1, 350, F, "Swiggy", "Rahul"), (5, 390, F, "Swiggy", "Asha"),
     (2, 240, Q, "Blinkit", "Asha"), (3, 220, C, "Uber", "Rahul"),
     (5, 700, "Shopping", "Local store", "Asha"), (6, 1100, F, "Spice Court", "Rahul")],
    [(0, 300, F, "Zomato", "Rahul"), (4, 420, F, "Swiggy", "Asha"),
     (1, 190, Q, "Zepto", "Asha"), (6, 230, Q, "Blinkit", "Asha"), (3, 200, C, "Ola", "Rahul"),
     (5, 1000, "Shopping", "Local store", "Asha"), (6, 900, F, "Cafe Lane", "Rahul")],
    [(2, 380, F, "Swiggy", "Rahul"), (5, 360, F, "Zomato", "Asha"),
     (1, 220, Q, "Blinkit", "Asha"), (3, 210, C, "Uber", "Rahul"),
     (4, 1400, "Shopping", "Local store", "Asha"), (6, 1000, F, "Spice Court", "Rahul")],
    # the week under review
    [(1, 300, "Shopping", "Local store", "Asha"),
     (0, 340, F, "Swiggy", "Rahul"), (2, 450, F, "Swiggy", "Asha"), (3, 290, F, "Zomato", "Rahul"),
     (5, 410, F, "Swiggy", "Asha"), (0, 180, Q, "Blinkit", "Asha"), (1, 240, Q, "Zepto", "Asha"),
     (3, 160, Q, "Blinkit", "Rahul"), (4, 310, Q, "Blinkit", "Asha"), (2, 280, C, "Uber", "Rahul"),
     (4, 350, C, "Uber", "Rahul"), (6, 900, F, "Cafe Lane", "Rahul")],
]
EVERY_WEEK = [(0, 60, Q, "Milk", "Asha"), (2, 250, Q, "Vegetables", "Asha"),
              (4, 120, C, "Auto", "Rahul"), (6, 60, Q, "Milk", "Rahul")]

# ---- the months before these weeks, for the Explore page ----

MONTHS = 12                     # full months before the month of today
DEEPAVALI = (date(2025, 10, 20), date(2026, 11, 8), date(2027, 10, 29), date(2028, 10, 17))
# days before the festival, amount, category, shop, member
FESTIVAL = [(7, 6400, "Shopping", "Chittu Textiles", "Asha"),
            (6, 8500, "Shopping", "Pixel Corner", "Rahul"),
            (4, 3000, "Shopping", "Vanavil Gifts", "Asha"),
            (3, 2300, "Shopping", "Rocket Crackers", "Rahul"),
            (2, 1850, Q, "Thenmozhi Sweets", "Asha")]
# how often in a month, from, to, category, shop, member
EACH_MONTH = [(1, 2400, 3200, Q, "Thendral Mart", "Asha"), (2, 160, 290, Q, "Blinkit", "Asha"),
              (2, 150, 270, Q, "Zepto", "Asha"), (2, 280, 420, F, "Zomato", "Asha"),
              (1, 750, 1050, F, "Cafe Lane", "Rahul"), (1, 850, 1150, F, "Spice Court", "Rahul"),
              (3, 170, 280, C, "Uber", "Rahul"), (2, 480, 620, "Fuel", "Kaveri Fuels", "Rahul"),
              (2, 600, 950, "Shopping", "Local store", "Asha"),
              (1, 750, 1100, "Baby", "Little Elephant", "Asha"),
              (1, 180, 420, "Health", "Pearl Medicals", "Asha"),
              (1, 420, 640, "Entertainment", "Star Talkies", "Rahul")]
# month number from the oldest, day, amount, category, shop, member
ONCE = [(0, 8, 18000, "Education", "Little Lamp School", "Asha"),
        (0, 18, 2150, "Utilities", "Electricity bill", "Asha"),
        (1, 12, 1450, "Shopping", "Sixer Sports", "Rahul"),
        (2, 14, 9200, "Health", "Poonthottam Hospital", "Rahul"),
        (2, 15, 1150, "Health", "Pearl Medicals", "Rahul"),
        (2, 18, 1980, "Utilities", "Electricity bill", "Asha"),
        (3, 9, 1600, "Shopping", "Chittu Textiles", "Asha"),
        (3, 22, 3200, "Shopping", "Pixel Corner", "Rahul"),
        (4, 18, 1720, "Utilities", "Electricity bill", "Asha")]
SWIGGY = [2, 2, 3, 4, 5, 6]     # orders in each month: a slow rise that Explore can find


def first_week(today: date) -> date:
    return review.review_week(today) - timedelta(weeks=len(WEEKS) - 1)


def first_day(today: date) -> date:
    """The first of the month where the book starts."""
    if not MONTHS:
        return first_week(today)
    return date.fromisoformat(ledger.shift(f"{today:%Y-%m}", -MONTHS) + "-01")


def year_rows(today: date) -> list[dict]:
    """One anonymised, altered year, moved so that it ends yesterday."""
    import csv
    recent, out = first_week(today), []
    with open(Path(__file__).with_name("demo_year.csv")) as f:
        for r in csv.DictReader(f):
            month, day = int(r["month"]), 1 if r["category"] == "Salary" else min(int(r["day"]), 28)
            year = today.year if (month, day) < (today.month, today.day) else today.year - 1
            when = date(year, month, day)
            # the five recent weeks bring their own small daily spends
            if when >= recent and r["category"] in ("Restaurants", "Groceries", "Transport", "Shopping"):
                continue
            out.append((when, int(r["amount"]), r["category"],
                        "" if r["category"] == "Other" else r["merchant"],     # fillers, not names
                        "Rahul" if r["category"] in ("Fuel", "EMI", "Salary") else "Asha"))
    return out


def earlier(today: date) -> list[dict]:
    end = first_week(today)
    return as_rows(x for x in year_rows(today) if x[0] < end and x[2] != "Salary")


def earlier_moves(today: date, spent: list[dict], bank: int, card: int, cash: int) -> list[dict]:
    """Cash from the ATM and the card bill, so the accounts make sense."""
    start, end = first_day(today), first_week(today)
    out, owed = [], 0
    for n in range((end - start).days):
        day = start + timedelta(days=n)
        base = {"kind": "transfer", "spent_on": day.isoformat(), "account_id": bank}
        owed += sum(r["amount"] for r in spent
                    if r["spent_on"] == day.isoformat() and r["account_id"] == card)
        if day.day == 4:
            out.append({**base, "amount": 2200, "to_account_id": cash, "member": "Asha",
                        "note": "Cash from ATM"})
        # the last bill clears the card, so the five weeks start with nothing owed
        if owed and (day.day == 20 and (end - day).days > 7 or day == end - timedelta(days=1)):
            out.append({**base, "amount": owed, "to_account_id": card, "member": "Rahul",
                        "note": "Credit card bill"})
            owed = 0
    return out


def balance(path: str, today: date, bank: int) -> None:
    """The earlier months change what the accounts opened with, not what they hold now.

    Before the five weeks, Rahul had a job that just paid for these months. So the bank does not
    start below zero, on whatever day the demo is built."""
    end = first_week(today).isoformat()
    accounts, entries = db.accounts(path), db.load_entries(path)
    then = ledger.balances(entries[entries.spent_on < end], accounts)
    paid_on = [day for n in range(MONTHS + 1)
               if (day := ledger.shift(f"{first_day(today):%Y-%m}", n) + "-01") < end]
    spent = next(a["opening"] for a in accounts if a["id"] == bank) - then[bank]
    salary = round(spent / max(len(paid_on), 1), -3)
    db.add([{"kind": "income", "amount": salary, "category": "Salary", "merchant": "Salary",
             "member": "Rahul", "account_id": bank, "spent_on": day} for day in paid_on],
           "sample", "Asha", path)
    then[bank] += salary * len(paid_on)
    for a in accounts:
        db.save_account({**a, "opening": 2 * a["opening"] - then[a["id"]]}, path)


def as_rows(found) -> list[dict]:
    return [{"spent_on": day.isoformat(), "amount": amount, "category": category,
             "merchant": shop, "note": "", "member": member}
            for day, amount, category, shop, member in sorted(found)]


def rows(today: date) -> list[dict]:
    monday = review.review_week(today)
    out = []
    for i, week in enumerate(WEEKS):
        start = monday - timedelta(weeks=len(WEEKS) - 1 - i)
        out += [(start + timedelta(days=d), *rest) for d, *rest in week + EVERY_WEEK]
    # a few expenses in the running week, up to yesterday
    running = monday + timedelta(weeks=1)
    out += [(running + timedelta(days=d), *rest) for d, *rest in EVERY_WEEK
            if running + timedelta(days=d) < today]
    return as_rows(out)


def build(path: str, today: date) -> None:
    """A clean copy of the demo, so the story always starts the same."""
    Path(path).write_bytes(_ready(today))


@lru_cache(maxsize=2)
def _ready(today: date) -> bytes:
    """The demo book of this day. It is made once, and each visitor gets a copy."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "demo.db")
        _make(path, today)
        return Path(path).read_bytes()


def _make(path: str, today: date) -> None:
    earlier_month = (today.replace(day=1) - timedelta(days=1)).isoformat()
    store.save_profile({**FAMILY, "examples": True, "actions": {"Order in one time less": {
        "state": "done", "value": 370, "on": earlier_month, "once": False, "until": earlier_month}}}, path)
    bank, card, cash = (db.save_account(
        {"name": n, "kind": k, "last4": "", "holder": h, "opening": o}, path)
        for n, k, h, o in ACCOUNTS)
    paid_from = {"Milk": cash, "Vegetables": cash, "Auto": cash, "Swiggy": card, "Zomato": card,
                 "Pixel Corner": card}
    past, entries = ([{**r, "account_id": paid_from.get(r["merchant"], bank)} for r in found]
                     for found in (earlier(today), rows(today)))
    # the past goes in first: the account that a person used last is the one with the highest id
    found = year_rows(today)
    pay = [{**r, "kind": "income", "account_id": bank} for r in as_rows(x for x in found if x[2] == "Salary")]
    late = [{**r, "account_id": bank} for r in as_rows(
        x for x in found if x[0] >= first_week(today) and x[2] != "Salary")]
    db.add(past + late + pay + entries, "sample", "Asha", path)
    monday = review.review_week(today)
    old, new = first_day(today).isoformat(), first_week(today).isoformat()
    for day, entry in ((8, {"kind": "expense", "amount": 149, "category": "Entertainment",
                             "merchant": "Netflix Mobile", "member": "Asha", "account_id": bank}),
                       (9, {"kind": "expense", "amount": 499, "category": "Entertainment",
                             "merchant": "Netflix Standard", "member": "Rahul", "account_id": bank}),
                       (10, {"kind": "expense", "amount": 799, "category": "Utilities",
                             "merchant": "Internet", "member": "Asha", "account_id": bank}),
                       (12, {"kind": "expense", "amount": 349, "category": "Utilities",
                             "merchant": "Jio recharge", "member": "Rahul", "account_id": bank}),
                       (15, {"kind": "expense", "amount": 149, "category": "Entertainment",
                             "merchant": "JioHotstar", "member": "Asha", "account_id": bank})):
        db.save_recurring({"freq": "monthly", "day": day, "active": True,
                           "start": old,
                           "entry": entry}, path)
    db.run_recurring(today, path, look_back=(today - first_day(today)).days)
    db.add([{"kind": "transfer", "amount": 2000, "spent_on": monday.isoformat(),
             "account_id": bank, "to_account_id": cash, "member": "Asha",
             "note": "Cash from ATM"}], "sample", "Asha", path)
    for weeks, amount in ((4, 500), (2, 500), (1, 1000)):
        db.add_goal_move(amount, monday - timedelta(weeks=weeks), "Asha", path)
    held = ledger.balances(db.load_entries(path), db.accounts(path))
    for acc in db.accounts(path):               # today's money in hand is made up
        want = {bank: 140000, card: -6000, cash: 3000}[acc["id"]]
        db.save_account({**acc, "opening": acc["opening"] + want - held[acc["id"]]}, path)
    # the step that the family chose one week before the review
    before = monday - timedelta(weeks=1)
    df = db.load(path)
    df = df[df.spent_on >= first_week(today).isoformat()]
    facts = review.facts(df, before, FAMILY)
    found = review.steps(facts)
    facts["step"] = next((s for s in found if s["group"] == "Shopping"), found[0] if found else None)
    db.save_review(before, facts, "", path)
    for kind, name, holder, low, high, monthly, days in HOLDINGS:
        db.save_holding({"kind": kind, "name": name, "holder": holder, "low": low, "high": high,
                         "monthly": monthly, "said_on": today.isoformat(), "ends_on":
                         (today + timedelta(days=days)).isoformat() if days else None}, path)
