"""Household numbers from the book. Plain Python, no model."""
import calendar

from core import db, ledger

COMMITTED = ("Rent", "EMI", "Utilities", "Family")
NEEDS = (*COMMITTED, "Groceries", "Health", "Fuel", "Education")


def months(book, n=12) -> list[str]:
    now = f"{book.today:%Y-%m}"
    return [ledger.shift(now, -i) for i in range(n, 0, -1)]


def numbers(book) -> dict:
    e, now = book.entries, f"{book.today:%Y-%m}"
    spend = e[e.kind == "expense"]
    seen = [m for m in months(book) if (spend.spent_on.str[:7] == m).any()] or [now]
    year = e[e.spent_on.str[:7].isin(seen)]
    out = {m: float(year[(year.kind == "expense") & year.spent_on.str.startswith(m)].amount.sum()) for m in seen}
    inn = {m: float(year[(year.kind == "income") & year.spent_on.str.startswith(m)].amount.sum()) for m in seen}
    ys = year[year.kind == "expense"]
    income, total = sum(inn.values()), sum(out.values())
    needs = float(ys[ys.category.isin(NEEDS)].amount.sum()) / len(seen)
    balances = ledger.balances(e, book.accounts)
    liquid = sum(balances[a["id"]] for a in book.accounts if a["kind"] in ("bank", "cash", "upi"))
    usual = sorted(out.values())[len(out) // 2]
    big = {m: v - usual for m, v in out.items() if v > usual * 1.4}
    this = e[e.spent_on.str.startswith(now)]
    pay = float(this[this.kind == "income"].amount.sum()) or income / len(seen)
    due = sum(r["entry"]["amount"] for r in db.recurring(book.path)
              if r["active"] and r["freq"] == "monthly" and r["entry"]["kind"] == "expense"
              and r["day"] > book.today.day)
    left = pay - float(this[this.kind == "expense"].amount.sum()) - due
    days = calendar.monthrange(book.today.year, book.today.month)[1] - book.today.day + 1
    return {"in": inn, "out": out, "needs": needs, "liquid": liquid, "big": big, "left": left,
            "days": days, "per_day": max(left, 0) / days,
            "committed": float(ys[ys.category.isin(COMMITTED)].amount.sum()) / income if income else None,
            "saving": 1 - total / income if income else None,
            "cover": liquid / needs if needs else None,
            "aside": sum(big.values()) / 12}


def timing(n: dict, start: int, price: int) -> tuple[list[tuple[int, float]], int | None]:
    """Spare money month by month, going by the same months last year, and the first month
    from which the price fits without going below one month of needs later."""
    net = {int(m[5:]): n["in"][m] - n["out"][m] for m in n["out"]}
    spare, path = n["liquid"] - n["needs"], []
    for k in range(9):
        month = (start - 1 + k) % 12 + 1
        spare += net.get(month, 0) if k else 0
        path.append((month, spare - price))
    good = next((i for i in range(7) if all(v >= 0 for _, v in path[i:i + 3])), None)
    return path, good
