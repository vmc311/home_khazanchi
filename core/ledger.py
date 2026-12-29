"""Sums for the entries page. Plain Python, no AI."""
from datetime import date, timedelta

import pandas as pd


def month_of(entries: pd.DataFrame, month: str) -> pd.DataFrame:
    return entries[entries.spent_on.str.startswith(month)]


def shift(month: str, by: int) -> str:
    year, number = map(int, month.split("-"))
    total = year * 12 + number - 1 + by
    return f"{total // 12}-{total % 12 + 1:02d}"


def totals(entries: pd.DataFrame) -> dict:
    """Transfers are not spending and not income."""
    by = entries.groupby("kind").amount.sum()
    return {k: float(by.get(k, 0)) for k in ("expense", "income")}


def search(entries: pd.DataFrame, words: str = "", member: str = "", account: int | None = None,
           category: str = "", names: dict[int, str] | None = None) -> pd.DataFrame:
    """Every word must appear in the shop, note, category, person or account."""
    out = entries
    if member:
        out = out[(out.member == member) | (out.to_member == member)]
    if account:
        out = out[(out.account_id == account).fillna(False)
                  | (out.to_account_id == account).fillna(False)]
    if category:
        out = out[out.category == category]
    if words.strip():
        names = names or {}

        def hit(r) -> bool:
            text = " ".join(str(x or "") for x in (
                r.merchant, r.note, r.category, r.member, r.to_member,
                "" if pd.isna(r.account_id) else names.get(r.account_id),
                "" if pd.isna(r.to_account_id) else names.get(r.to_account_id))).lower()
            return all(w in text for w in words.lower().split())

        out = out[pd.Series([hit(r) for r in out.itertuples()], index=out.index, dtype=bool)]
    return out


def balances(entries: pd.DataFrame, accounts: list[dict]) -> dict[int, float]:
    """Opening balance, plus money in, less money out. A card that owes money is below zero."""
    out = {a["id"]: float(a["opening"]) for a in accounts}
    for r in entries.itertuples():
        sign = 1 if r.kind == "income" else -1
        if not pd.isna(r.account_id) and r.account_id in out:
            out[r.account_id] += sign * r.amount
        if r.kind == "transfer" and not pd.isna(r.to_account_id) and r.to_account_id in out:
            out[r.to_account_id] += r.amount
    return out


def who_spent(expenses: pd.DataFrame) -> pd.DataFrame:
    """Category rows, one column for each person, and a total."""
    if expenses.empty:
        return pd.DataFrame()
    table = expenses.assign(member=expenses.member.replace("", "Not set")).pivot_table(
        index="category", columns="member", values="amount", aggfunc="sum", fill_value=0)
    table["Total"] = table.sum(axis=1)
    table.columns.name = table.index.name = None
    return table.sort_values("Total", ascending=False)


def upcoming(recurring: list[dict], today: date, days: int = 31, most: int | None = 3) -> list[dict]:
    """The next monthly bills. Daily ones and income would only fill the space."""
    out = []
    for r in recurring:
        if not r["active"] or r["freq"] != "monthly" or r["entry"]["kind"] != "expense":
            continue
        first = max(date.fromisoformat(r["start"]), today + timedelta(days=1))
        day = next((d for d in (first + timedelta(days=i) for i in range(31))
                    if d.day == r["day"]), None)
        if day and day <= today + timedelta(days=days):
            e = r["entry"]
            out.append({"day": day, "amount": e["amount"],
                        "name": e.get("merchant") or e.get("note") or e["category"]})
    return sorted(out, key=lambda x: x["day"])[:most]


def missing(row: dict, accounts: list[dict]) -> list[str]:
    """What the user must fill before the save. An account is a must only for a transfer."""
    out = [] if row.get("amount") and row["amount"] > 0 else ["amount"]
    if row["kind"] == "transfer":
        source, target = row.get("account_id"), row.get("to_account_id")
        if not source:
            out.append("from account")
        if (not target or target == source) and not row.get("to_member"):
            out.append("to account or person")
    return out


def rupees(amount: float) -> str:
    """Indian grouping: ₹1,50,000. Paise show only when there are any."""
    sign, amount = ("−" if amount < 0 else ""), round(abs(amount), 2)
    whole, paise = f"{amount:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return f"{sign}₹{','.join([*groups, tail])}{'' if paise == '00' else '.' + paise}"
