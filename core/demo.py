"""Made-up data for the demo family. Every name and amount is invented."""
import os
import tempfile
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from core import db, review, store

FAMILY = {
    "space": "Asha and Rahul", "members": ["Asha", "Rahul"], "cut": 15,
    "goal": {"name": "School fund", "target": 60000, "saved": 12000, "months": 24},
    "moment": "After the baby sleeps",
    "budgets": {"Restaurants": 8000, "Groceries": 6000, "Shopping": 4000, "Transport": 3000},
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
    return [{"spent_on": day.isoformat(), "amount": amount, "category": category,
             "merchant": shop, "note": "", "member": member}
            for day, amount, category, shop, member in sorted(out)]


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
    store.save_profile(FAMILY, path)
    bank, card, cash = (db.save_account(
        {"name": n, "kind": k, "last4": "", "holder": h, "opening": o}, path)
        for n, k, h, o in ACCOUNTS)
    paid_from = {"Milk": cash, "Vegetables": cash, "Auto": cash, "Swiggy": card, "Zomato": card}
    entries = [{**r, "account_id": paid_from.get(r["merchant"], bank)} for r in rows(today)]
    db.add(entries, "sample", "Asha", path)
    monday = review.review_week(today)
    opening = (monday - timedelta(weeks=len(WEEKS) - 1)).isoformat()
    for day, entry in ((1, {"kind": "income", "amount": 85000, "category": "Salary",
                            "merchant": "Salary", "member": "Rahul", "account_id": bank}),
                       (2, {"kind": "expense", "amount": 22000, "category": "Rent",
                            "merchant": "House rent", "member": "Asha", "account_id": bank}),
                       (5, {"kind": "expense", "amount": 6500, "category": "EMI",
                            "merchant": "Scooter EMI", "member": "Rahul", "account_id": bank}),
                       (10, {"kind": "expense", "amount": 799, "category": "Utilities",
                             "merchant": "Internet", "member": "Asha", "account_id": bank}),
                       (12, {"kind": "expense", "amount": 349, "category": "Utilities",
                             "merchant": "Jio recharge", "member": "Rahul", "account_id": bank}),
                       (15, {"kind": "expense", "amount": 149, "category": "Entertainment",
                             "merchant": "JioHotstar", "member": "Asha", "account_id": bank})):
        db.save_recurring({"freq": "monthly", "day": day, "start": opening, "active": True,
                           "entry": entry}, path)
    db.run_recurring(today, path)
    db.add([{"kind": "transfer", "amount": 2000, "spent_on": monday.isoformat(),
             "account_id": bank, "to_account_id": cash, "member": "Asha",
             "note": "Cash from ATM"}], "sample", "Asha", path)
    for weeks, amount in ((4, 500), (2, 500), (1, 1000)):
        db.add_goal_move(amount, monday - timedelta(weeks=weeks), "Asha", path)
    # the step that the family chose one week before the review
    before = monday - timedelta(weeks=1)
    df = db.load(path)
    facts = review.facts(df, before, FAMILY)
    facts["step"] = next(s for s in review.steps(facts) if s["group"] == "Shopping")
    db.save_review(before, facts, "", path)
    for kind, name, holder, low, high, monthly, days in HOLDINGS:
        db.save_holding({"kind": kind, "name": name, "holder": holder, "low": low, "high": high,
                         "monthly": monthly, "said_on": today.isoformat(), "ends_on":
                         (today + timedelta(days=days)).isoformat() if days else None}, path)
