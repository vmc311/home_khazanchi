"""What the family told the app about its home. Plain Python, no AI.

A fact changes what the app does: a kept group is never a step, and a one-time expense is
never a leak. All text here comes from fixed templates.
"""
from datetime import date

import pandas as pd

from core.ledger import rupees

KINDS = {"person": "Person or payee", "repeat": "Every month", "keep": "Keep or cut",
         "one_time": "One time or not"}

# (stored value, label on the button). The question and the change form use the same list.
OPTIONS = {
    "person": [("rent", "Rent"), ("loan", "A loan"), ("gift", "A gift"),
               ("help", "Help at home"), ("family", "Family"), ("other", "Something else")],
    "repeat": [("yes", "Yes, every month"), ("no", "No")],
    "one_time": [("once", "One time"), ("again", "It will come again")],
    "keep": [("keep", "Keep it"), ("cut", "We can cut it")],
}
SAID = {
    ("person", "rent"): "Payments with {} are for rent.",
    ("person", "loan"): "Payments with {} are for a loan.",
    ("person", "gift"): "Payments with {} are gifts.",
    ("person", "help"): "{} helps at home.",
    ("person", "family"): "{} is family.",
    ("person", "other"): "Payments with {} are for something else.",
    ("repeat", "yes"): "{} comes every month.",
    ("repeat", "no"): "{} does not come every month.",
    ("one_time", "once"): "{} was one time. I leave it out of the comparison.",
    ("one_time", "again"): "{} will come again.",
}


def sentence(fact: dict) -> str:
    name, value = fact["subject"], fact["value"]
    if fact["kind"] == "keep":
        return (f"You want to keep {name.lower()}. I never offer it as a step." if value == "keep"
                else f"You can cut {name.lower()}.")
    return SAID.get((fact["kind"], value), "{}: " + str(value)).replace("{}", name)


def kept(facts: list[dict]) -> set[str]:
    """Groups that the family wants to keep. The review never offers them as a step."""
    return {f["subject"] for f in facts if (f["kind"], f["value"]) == ("keep", "keep")}


def payment_name(row) -> str:
    """One expense in words. If the entry changes, an old fact stops matching it."""
    day = date.fromisoformat(row.spent_on)
    return f"{row.merchant or row.category}, {rupees(row.amount)} on {day.day} {day:%b %Y}"


def once(facts: list[dict], expenses: pd.DataFrame) -> set[int]:
    """Ids of the expenses that the family called one time. One fact hides one expense only."""
    names = {f["subject"] for f in facts if (f["kind"], f["value"]) == ("one_time", "once")}
    if not names:
        return set()
    found = {payment_name(r): int(r.id) for r in expenses.itertuples()}
    return {found[name] for name in names if name in found}
