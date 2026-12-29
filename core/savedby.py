"""What the family did with Khazanchi's suggestions. Only "done" counts as saved."""
from core import db, ledger


def netflix(book) -> list[tuple[str, str, float]]:
    """A second Netflix plan is spare when one plan already has two screens."""
    plans = sorted(r["entry"]["amount"] for r in db.recurring(book.path)
                   if r["active"] and r["entry"].get("merchant", "").startswith("Netflix"))
    if len(plans) < 2 or plans[-1] < 499:
        return []
    return [("Stop the second Netflix plan",
             f"You pay for two plans. The {ledger.rupees(plans[-1])} plan already allows two screens "
             "at home.", float(plans[0]))]


def chosen(book) -> dict:
    return (book.profile or {}).get("actions", {})


def counted(book, month: str) -> list[tuple[str, float]]:
    """A monthly saving counts from the month it was done. Category cuts are not counted: not proven."""
    return [(t, a["value"]) for t, a in chosen(book).items()
            if a["state"] == "done" and not a["once"]
            and (a["on"][:7] == month if a.get("single") else a["on"][:7] <= month)]


def by_month(book, n: int = 6) -> list[tuple[str, list]]:
    now = f"{book.today:%Y-%m}"
    return [(m, found) for m in (ledger.shift(now, -i) for i in range(n)) if (found := counted(book, m))]
