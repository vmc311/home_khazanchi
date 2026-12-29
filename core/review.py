"""The rules of the Sunday review. Plain Python, no AI.

A week runs from Monday to Sunday. Extra is this week minus the usual week, for each group in
config.py. It is money to look at. It is not a saving until the next week is lower.
Saved reviews keep the older name of the list, "leaks", so that they still load.
"""
import re
from datetime import date, timedelta
from functools import lru_cache
from statistics import median

import pandas as pd

from config import CATEGORY_GROUPS, DELIVERY, SHOPS

MIN_GAP = 100          # rupees
MIN_SHARE = 0.20       # 20% of the usual amount
REPEAT = 3             # orders in one week are a habit
FULL_WEEK = 4          # days logged for a review that is not partial
NUDGE_AT = 5           # delivery orders in 7 days


# ---- weeks and groups ----

def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def review_week(today: date) -> date:
    """Monday of the last finished week. On a Sunday, the week that ends today."""
    this = monday_of(today)
    return this if today.weekday() == 6 else this - timedelta(weeks=1)


@lru_cache(maxsize=4096)
def group_of(category: str, merchant: str, note: str = "") -> str | None:
    for text in (merchant or "", note or ""):
        for group, names in SHOPS.items():
            if any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text.lower()) for n in names):
                return group
    return CATEGORY_GROUPS.get(category)


def tag(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["day"] = [date.fromisoformat(d) for d in df.spent_on]
    df["group"] = [group_of(c, m, n) for c, m, n in zip(df.category, df.merchant, df.note)]
    return df


def between(df: pd.DataFrame, first: date, last: date) -> pd.DataFrame:
    keep = pd.Series([first <= d <= last for d in df.day], index=df.index, dtype=bool)
    return df[keep]


def in_week(df: pd.DataFrame, monday: date) -> pd.DataFrame:
    return between(df, monday, monday + timedelta(days=6))


def logged(df: pd.DataFrame, quiet: set[str]) -> set[str]:
    """Days when a person logged something. Automatic entries do not count."""
    by_hand = df[df.recurring_id.isna()] if "recurring_id" in df else df
    return set(by_hand.spent_on) | set(quiet)


def days_logged(df: pd.DataFrame, quiet: set[str], monday: date) -> int:
    days = {(monday + timedelta(days=i)).isoformat() for i in range(7)}
    return len(days & logged(df, quiet))


def _history(df: pd.DataFrame, monday: date) -> list[date]:
    """Up to four earlier weeks, not before the first expense."""
    if df.empty:
        return []
    first = monday_of(min(df.day))
    weeks = [monday - timedelta(weeks=k) for k in range(1, 5)]
    return [w for w in weeks if w >= first]


def _usual(df: pd.DataFrame, monday: date, group: str | None = None) -> float | None:
    """Middle value of the last four weeks. None if there are fewer than two."""
    weeks = _history(df, monday)
    if len(weeks) < 2:
        return None
    totals = dict.fromkeys(weeks, 0.0)          # one pass, because each review asks this often
    for day, name, amount in zip(df.day, df.group, df.amount):
        if (name == group if group else isinstance(name, str)) and (w := monday_of(day)) in totals:
            totals[w] += amount
    return float(median(totals.values()))


# ---- the parts of the review ----

def leaks(df: pd.DataFrame, monday: date) -> list[dict]:
    """The extra of each group that is clearly above its usual week, the largest first."""
    out = [{**x, "amount": x["week"] - x["usual"]} for x in _groups(df, monday)
           if _above(x["week"], x["usual"])]
    return sorted(out, key=lambda x: -x["amount"])


def habits(df: pd.DataFrame, monday: date) -> list[dict]:
    """Groups with many orders that are not extra: about the usual, or no usual is known yet."""
    out = [x for x in _groups(df, monday) if x["orders"] >= REPEAT
           and not _above(x["week"], x["usual"]) and not _above(x["usual"], x["week"], x["usual"])]
    return sorted(out, key=lambda x: -x["week"])


def _groups(df: pd.DataFrame, monday: date) -> list[dict]:
    week = in_week(df, monday)
    out = []
    for group, rows in week[week.group.notna()].groupby("group"):
        usual = _usual(df, monday, group)
        out.append({"group": group, "orders": len(rows), "week": round(float(rows.amount.sum())),
                    "fees": round(float(rows.fee.fillna(0).sum())),
                    "usual": None if usual is None else round(usual)})
    return out


def _above(high: float | None, low: float | None, usual: float | None = None) -> bool:
    """A clear gap: ₹100 and 20% of the usual amount. Unknown is never a gap."""
    if high is None or low is None:
        return False
    return high - low >= max(MIN_GAP, MIN_SHARE * (low if usual is None else usual))


def win(df: pd.DataFrame, monday: date, days: int, set_aside: float = 0) -> dict:
    """A fall counts only in a well-logged week. A missed day is not a win."""
    falls = []
    if days >= FULL_WEEK:
        week = in_week(df, monday)
        for group in df.group.dropna().unique():
            usual = _usual(df, monday, group)
            now = float(week[week.group == group].amount.sum())
            if usual and usual - now >= max(MIN_GAP, MIN_SHARE * usual):
                falls.append((usual - now, group, now, usual))
    if falls:
        amount, group, now, usual = max(falls)
        return {"kind": "down", "group": group, "amount": round(amount),
                "now": round(now), "usual": round(usual)}
    if set_aside > 0:
        return {"kind": "goal", "amount": round(set_aside)}
    return {"kind": "days", "days": days}


def weekly_range(df: pd.DataFrame, monday: date, cut: int) -> dict | None:
    """Two rounded figures for all groups together. None until there is history."""
    usual = _usual(df, monday)
    if not usual:
        return None

    def down(x: float) -> int:
        return int(x // 50 * 50)

    return {"low": down(usual * (1 - cut / 100)), "high": down(usual)}


def last_weeks(df: pd.DataFrame, monday: date) -> list[tuple[date, float]]:
    """Total of all groups in this week and up to four weeks before it."""
    out = []
    for w in [*reversed(_history(df, monday)), monday]:
        rows = in_week(df, w)
        out.append((w, float(rows[rows.group.notna()].amount.sum())))
    return out


def step_result(df: pd.DataFrame, monday: date, previous: dict | None, days: int) -> dict | None:
    """Did the group fall after the family chose it as last week's step?"""
    if not previous:
        return None
    week = in_week(df, monday)
    after = round(float(week[week.group == previous["group"]].amount.sum()))
    status = "unknown" if days < FULL_WEEK else "lower" if after < previous["before"] else "same"
    return {"group": previous["group"], "before": previous["before"], "after": after,
            "status": status}


def steps(facts: dict) -> list[dict]:
    """Up to three possible steps: the extra ones, then habits. The value is one average order.

    A group that the family wants to keep stays in the lists, but it is never a step."""
    rows = [*facts["leaks"], *facts.get("often", ())]
    return [{"group": x["group"], "before": x["week"], "value": round(x["week"] / x["orders"])}
            for x in rows if x["group"] not in facts.get("kept", ())][:3]


def facts(df: pd.DataFrame, monday: date, profile: dict, quiet: set[str] = frozenset(),
          moves: list[dict] = (), previous: dict | None = None,
          kept: set[str] = frozenset(), once: set[int] = frozenset()) -> dict:
    """Everything that the screen shows and the voice says.

    kept: groups that are never a step. once: ids of one-time expenses. They stay in every
    total, but the extra, a win and a step compare the week without them,
    and without the entries that the app adds by itself."""
    df = tag(df)
    calm = df[~df.id.isin(once)] if once else df
    if "recurring_id" in calm:              # a planned monthly payment is no surprise in its week
        calm = calm[calm.recurring_id.isna()]
    week = in_week(df, monday)
    days = days_logged(df, set(quiet), monday)
    end = (monday + timedelta(days=6)).isoformat()
    aside = sum(m["amount"] for m in moves if monday.isoformat() <= m["moved_on"] <= end)
    out = {
        "week_start": monday.isoformat(), "days": days, "partial": days < FULL_WEEK,
        "total": round(float(week.amount.sum())),
        "group_total": round(float(week[week.group.notna()].amount.sum())),
        "leaks": leaks(calm, monday), "often": habits(calm, monday),
        "new": len(_history(calm, monday)) < 2,      # no usual week is known yet
        "win": win(calm, monday, days, aside),
        "range": weekly_range(df, monday, profile.get("cut", 15)),
        "last_step": step_result(calm, monday, previous, days),
        "kept": sorted(kept),
        "once": round(float(week[week.id.isin(once) & week.group.notna()].amount.sum())),
    }
    out["step"] = next(iter(steps(out)), None)
    return out


def days_to_insights(expenses: pd.DataFrame, quiet: set[str]) -> int:
    """Insights open after four logged days. Before that, there is too little to say."""
    return max(FULL_WEEK - len(logged(expenses, quiet)), 0)


# ---- small messages between reviews ----

def last_logged(df: pd.DataFrame, quiet: set[str]) -> date | None:
    days = logged(df, quiet)
    return date.fromisoformat(max(days)) if days else None


def missed_days(df: pd.DataFrame, quiet: set[str], today: date) -> int:
    """Full days without an entry since the last one. Today does not count."""
    last = last_logged(df, quiet)
    return max((today - last).days - 1, 0) if last else 0


def fact_after_save(df: pd.DataFrame, new_ids: list[int], today: date) -> str:
    """One useful fact about what the user just saved."""
    df = tag(df)
    new = df[df.id.isin(new_ids)]
    if new.empty:
        return ""
    week = in_week(df, monday_of(today))
    grouped = new[new.group.notna()]
    if not grouped.empty:
        group = grouped.sort_values("amount").group.iloc[-1]
        same = week[week.group == group]
        if len(same) >= 2:
            return (f"{group}: {len(same)} times this week, ₹{same.amount.sum():,.0f} in total.")
        amount = float(grouped[grouped.group == group].amount.max())
        return (f"If you spend ₹{amount:,.0f} on {group.lower()} every week, "
                f"it is about ₹{amount * 52:,.0f} a year.")
    return (f"This week so far: ₹{week.amount.sum():,.0f} in {len(week)} "
            f"{'expense' if len(week) == 1 else 'expenses'}.")


def delivery_orders(df: pd.DataFrame, today: date) -> tuple[int, float]:
    """Count and total of delivery orders in the last 7 days."""
    rows = between(tag(df), today - timedelta(days=6), today)
    rows = rows[rows.group.isin(DELIVERY)]
    return len(rows), float(rows.amount.sum())
