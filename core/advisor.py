"""Ask before you buy. Python finds and checks the facts. Sarvam only finds the words.

The model never sees a rupee amount and never writes a number. It writes marks such as
[PRICE], and this file puts the real values in. So a wrong number is not possible.
"""
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

import config
from core import ledger, plan, review
from core.speech import CATEGORY_TA, count, tamil_number

MOST = 3                       # facts in one answer
MARK = re.compile(r"\[([A-Z_]+)\]")
# Orders and blame. The family decides, so the app does not say these.
BANNED = ("வாங்காதீர்கள்", "வாங்காதே", "வாங்க வேண்டாம்", "வாங்கக் கூடாது", "வாங்கக்கூடாது",
          "கண்டிப்பாக வாங்க", "வீண்", "தேவையில்லாத", "தப்பு", "don't buy", "should not", "waste")
NUMBER_WORDS = ("நூறு", "ஆயிர", "லட்ச", "கோடி")


@dataclass
class Answer:
    kind: str                                  # want, need or price (the price is missing)
    item: str
    amount: float | None
    facts: list[dict] = field(default_factory=list)


def _fact(text: str, tamil: str, meaning: str, **values) -> dict:
    """values: mark name to (text for the screen, Tamil words for the voice)."""
    return {"text": text, "tamil": tamil, "meaning": meaning, "values": values}


def _rupee(value: float) -> tuple[str, str]:
    return ledger.rupees(round(value)), f"{tamil_number(round(value))} ரூபாய்"


def _days(n: int) -> tuple[str, str]:
    return f"{n} {'day' if n == 1 else 'days'}", f"{count(n)} நாள்"


def about_goal(amount: float, goal: dict | None) -> dict | None:
    monthly = plan.goal_per_month(goal) if goal else 0
    if not monthly or amount < monthly / 4:    # a small price says nothing about the goal
        return None
    months = amount / monthly
    if months >= 1.5:
        n = round(months)
        size = (f"{n} months", f"{count(n)} மாத")
    elif months >= 0.75:
        size = ("one month", "ஒரு மாத")
    else:
        size = ("half a month", "அரை மாத")
    return _fact(f"This is about {size[0]} of your plan for {goal['name']}.",
                 "இது உங்கள் இலக்குக்கு ஒதுக்கும் [GOAL_TIME] பணம்.",
                 "[GOAL_TIME] = how much of the monthly goal money this price equals, "
                 "for example 'two months of'", GOAL_TIME=size)


def about_bills(bills: list[dict], today: date) -> dict | None:
    soon = [b for b in bills if b["day"] <= today + timedelta(days=7)]
    if not soon:
        return None
    total = _rupee(sum(b["amount"] for b in soon))
    days = _days((soon[0]["day"] - today).days)
    text = (f"{soon[0]['name']}, {total[0]}, is due in {days[0]}." if len(soon) == 1 else
            f"{len(soon)} bills, {total[0]} together, are due in the next 7 days.")
    return _fact(text,
                 "[BILL_DAYS] கழித்து, [BILLS] கட்டணம் வருகிறது.",
                 "[BILLS] = bills due in the next week. [BILL_DAYS] = days until the first bill",
                 BILLS=total, BILL_DAYS=days)


def about_same(item: str, category: str, merchant: str, expenses: pd.DataFrame,
               today: date) -> dict | None:
    """The last time the family bought this item, or bought from this shop."""
    since = (today - timedelta(days=90)).isoformat()
    recent = expenses[(expenses.spent_on >= since) & (expenses.category == category)]
    words = {w for w in re.findall(r"\w{4,}", item.lower())} | (
        {merchant.lower()} if merchant else set())
    for r in recent.sort_values("spent_on", ascending=False).itertuples():
        text = f"{r.merchant} {r.note}".lower()
        if any(w in text for w in words):
            days = (today - date.fromisoformat(r.spent_on)).days
            when = ("today", "இன்று") if days == 0 else (
                f"{_days(days)[0]} ago", f"{_days(days)[1]} முன்பு")
            paid = _rupee(r.amount)
            return _fact(f"You paid {paid[0]} for {r.merchant or r.note} {when[0]}.",
                         "[LAST_TIME] இதே போல [LAST_PRICE] செலவு செய்தீர்கள்.",
                         "[LAST_PRICE] = what they paid for a similar thing. "
                         "[LAST_TIME] = when that was", LAST_PRICE=paid, LAST_TIME=when)
    return None


def about_group(category: str, merchant: str, expenses: pd.DataFrame, today: date) -> dict | None:
    """This week in the same group, such as cabs or shopping."""
    group = review.group_of(category, merchant)
    if not group:
        return None
    week = review.in_week(review.tag(expenses), review.monday_of(today))
    week = week[week.group == group]
    if week.empty:
        return None
    total, times = _rupee(week.amount.sum()), len(week)
    return _fact(f"{group} this week: {total[0]}, {times} {'time' if times == 1 else 'times'}.",
                 f"இந்த வாரம் {CATEGORY_TA.get(category, 'இந்த வகை')} செலவு [WEEK].",
                 "[WEEK] = what they spent on this kind of thing this week", WEEK=total)


def answer(item: str, row: dict, expenses: pd.DataFrame, goal: dict | None, bills: list[dict],
           today: date) -> Answer:
    amount, category, merchant = row["amount"], row["category"], row.get("merchant") or ""
    if category in config.NEEDS and review.group_of(category, merchant) is None:
        return Answer("need", item, amount)
    if not amount:
        return Answer("price", item, None)
    found = [about_goal(amount, goal), about_bills(bills, today),
             about_same(item, category, merchant, expenses, today),
             about_group(category, merchant, expenses, today)]
    return Answer("want", item, amount, [f for f in found if f][:MOST])


# ---- words ----

FIXED = {
    "need": ("This is a need. Buy it when you need it. I will only keep the entry.",
             "இது தேவையான செலவு. தேவைப்படும்போது வாங்குங்கள்."),
    "none": ("Your book has nothing that speaks for or against this. It is your choice.",
             "உங்கள் கணக்கில் இதைப் பற்றி எதுவும் இல்லை. முடிவு உங்களுடையது."),
    "advice": ("I can show what you own and owe. I do not say where to invest or which loan to "
               "take. For that, ask an adviser registered with SEBI, or your bank.",
               "எதில் முதலீடு செய்யலாம், எந்தக் கடன் வாங்கலாம் என்று நான் சொல்வதில்லை. "
               "பதிவு பெற்ற ஆலோசகரிடம் கேளுங்கள்."),
    "distress": ("That sounds hard, and you do not have to solve it alone. Do not take a new loan "
                 "to pay an old one today. Call your bank and ask for more time or a smaller EMI. "
                 "If a lender threatens you, you can complain to the RBI at cms.rbi.org.in.",
                 "இது கஷ்டமான நேரம். நீங்கள் தனியாக இல்லை. பழைய கடனுக்காக இன்று புதுக் கடன் "
                 "வாங்காதீர்கள். வங்கியிடம் கூடுதல் நேரம் கேளுங்கள்."),
    "other": ("I can log an expense, or help you think before you buy. Try: headphones 4000, "
              "vaangalama?", "செலவைச் சொல்லுங்கள், அல்லது வாங்கும் முன் என்னைக் கேளுங்கள்."),
}


def fixed_script(facts: list[dict]) -> str:
    """The same facts in sentences that the team wrote."""
    return " ".join(f["tamil"] for f in facts[:2]) + " முடிவு உங்களுடையது."


def problem(script: str, facts: list[dict]) -> str:
    """Why this wording cannot be used. Empty if it is safe."""
    marks, known = MARK.findall(script), {k for f in facts for k in f["values"]}
    rest = MARK.sub("", script)
    if not marks:
        return "it has no fact"
    if set(marks) - known:
        return "it has an unknown mark"
    if len(marks) != len(set(marks)):
        return "it repeats a mark"
    if any(c.isdigit() for c in rest) or "₹" in rest or any(w in rest for w in NUMBER_WORDS):
        return "it has a number of its own"
    if "[" in rest or "]" in rest:
        return "it has a broken mark"
    if any(w in script.lower() for w in BANNED):
        return "it gives an order or blames"
    if len(script) > 400:
        return "it is too long"
    if not re.search(r"[\u0B80-\u0BFF]", rest):
        return "it is not Tamil"
    return ""


def fill(script: str, facts: list[dict], voice: bool) -> str:
    values = {k: v for f in facts for k, v in f["values"].items()}
    return MARK.sub(lambda m: values[m[1]][1 if voice else 0], script)


def safe_script(draft: str, facts: list[dict]) -> tuple[str, str]:
    """The model's wording if it passes the check, else the fixed one, and the reason."""
    why = problem(draft, facts)
    return (fixed_script(facts), why) if why else (draft, "")
