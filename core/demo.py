"""Made-up data for the two stories. Every name and amount is invented."""
import os
from datetime import date

from core import db, store
from core.plan import last_month

FAMILY = {
    "kind": "Household", "space": "Asha and Rahul", "members": ["Asha", "Rahul"],
    "income": 150000, "fixed": 55000, "focus": "Restaurants",
    "focus_estimate": 6000, "cut": 25,
    "goal": {"name": "Emergency fund", "target": 300000, "saved": 60000, "months": 18},
}
CLINIC = {
    "kind": "Clinic", "space": "Dr. Meera's Dental Clinic", "members": ["Dr. Meera", "Front desk"],
    "income": 300000, "fixed": 120000, "focus": "Business supplies",
    "focus_estimate": 40000, "cut": 10,
    "goal": {"name": "New dental chair", "target": 400000, "saved": 100000, "months": 12},
}

# (month: 0 = this, 1 = last; day; amount; category; merchant; note; who; ledger)
FAMILY_ROWS = [
    (1, 3, 2400, "Restaurants", "Spice Court", "dinner", "Rahul", "Home"),
    (1, 14, 2100, "Restaurants", "Cafe Lane", "brunch", "Asha", "Home"),
    (1, 24, 1500, "Restaurants", "Spice Court", "takeaway", "Rahul", "Home"),
    (1, 5, 2000, "Fuel", "BPCL pump", "petrol", "Rahul", "Home"),
    (1, 19, 2000, "Fuel", "BPCL pump", "petrol", "Rahul", "Home"),
    (1, 7, 3200, "Baby", "Little Store", "diapers", "Asha", "Home"),
    (1, 9, 1800, "Health", "Child Clinic", "vaccination", "Asha", "Home"),
    (1, 2, 9500, "Groceries", "Fresh Mart", "monthly groceries", "Asha", "Home"),
    (0, 4, 1900, "Restaurants", "Spice Court", "dinner", "Rahul", "Home"),
    (0, 16, 1300, "Restaurants", "Cafe Lane", "lunch", "Asha", "Home"),
    (0, 6, 2000, "Fuel", "BPCL pump", "petrol", "Rahul", "Home"),
    (0, 20, 2000, "Fuel", "BPCL pump", "petrol", "Rahul", "Home"),
    (0, 8, 2900, "Baby", "Little Store", "diapers", "Asha", "Home"),
    (0, 3, 9200, "Groceries", "Fresh Mart", "monthly groceries", "Asha", "Home"),
]
CLINIC_ROWS = [
    (1, 2, 12000, "Business supplies", "Vendor A", "gloves, 20 boxes at 600", "Front desk", "Business"),
    (1, 12, 22000, "Business supplies", "Dental Lab", "crowns", "Dr. Meera", "Business"),
    (1, 20, 9000, "Business supplies", "Vendor A", "composite", "Front desk", "Business"),
    (1, 8, 4200, "Utilities", "Power company", "clinic electricity", "Front desk", "Business"),
    (1, 15, 5000, "Fuel", "BPCL pump", "petrol", "Dr. Meera", "Home"),
    (0, 2, 10400, "Business supplies", "Vendor B", "gloves, 20 boxes at 520", "Front desk", "Business"),
    (0, 11, 18000, "Business supplies", "Dental Lab", "crowns", "Dr. Meera", "Business"),
    (0, 9, 4100, "Utilities", "Power company", "clinic electricity", "Front desk", "Business"),
    (0, 14, 5000, "Fuel", "BPCL pump", "petrol", "Dr. Meera", "Home"),
]

BOOKS = {
    "Demo: young family": ("demo_family.db", FAMILY, FAMILY_ROWS),
    "Demo: dental clinic": ("demo_clinic.db", CLINIC, CLINIC_ROWS),
}


def build(name: str, today: date) -> str:
    """Rebuild the demo file from scratch so the story always starts clean."""
    path, profile, rows = BOOKS[name]
    if os.path.exists(path):
        os.remove(path)
    store.save_profile(profile, path)
    for ago, day, amount, category, merchant, note, who, ledger in rows:
        month = last_month(today) if ago else today.strftime("%Y-%m")
        day = day if ago else min(day, today.day)
        db.add([{"spent_on": f"{month}-{day:02d}", "amount": amount, "category": category,
                 "merchant": merchant, "note": note, "ledger": ledger}],
               "sample", who, False, path)
    return path
