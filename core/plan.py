"""All the money maths. Plain Python, no AI, so every number can be explained."""
from datetime import date, timedelta

FIXED = ["Rent", "EMI", "Salaries"]  # already counted in "fixed costs"


def goal_per_month(goal: dict) -> float:
    return max(goal["target"] - goal["saved"], 0) / max(goal["months"], 1)


def last_month(today: date) -> str:
    return (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")


def month_total(df, month: str, category: str | None = None) -> float:
    rows = df[df.spent_on.str.startswith(month)]
    if category:
        rows = rows[rows.category == category]
    return float(rows.amount.sum())


def summary(profile: dict, df, today: date) -> dict:
    month = today.strftime("%Y-%m")
    this = df[df.spent_on.str.startswith(month)]
    flexible = float(this[~this.category.isin(FIXED)].amount.sum())
    save = goal_per_month(profile["goal"])
    spendable = profile["income"] - profile["fixed"] - save
    focus = profile["focus"]
    before = month_total(df, last_month(today), focus)
    # with no history yet, fall back to the user's own estimate
    base = before or profile["focus_estimate"]
    return {
        "save": save,
        "spendable": spendable,
        "spent": flexible,
        "left": spendable - flexible,
        "focus_now": month_total(df, month, focus),
        "focus_base": base,
        "focus_target": base * (1 - profile["cut"] / 100),
        "base_is_estimate": not before,
    }


def fuel_card(monthly_fuel: float) -> tuple[int, int]:
    """BPCL SBI Card Octane: per month (fee waived, fee paid). Checked 25 Dec 2026."""
    gain = min(monthly_fuel * 0.0625, 625)
    fee = 1499 * 1.18 / 12
    return round(gain), round(gain - fee)


def next_step(df, s: dict, profile: dict, today: date) -> str:
    """The single most useful thing to do now."""
    if df.empty:
        return "Add your first expense. Say something you paid for today."
    if s["spendable"] <= 0:
        return "Your goal needs more than is left after fixed costs. Give it more months."
    if s["left"] < 0:
        return f"You are ₹{-s['left']:,.0f} over this month. Pause non-essential spends."
    focus = profile["focus"]
    if s["focus_target"] and s["focus_now"] > s["focus_target"]:
        return f"{focus} is past its ₹{s['focus_target']:,.0f} target. Hold it till next month."
    if df.spent_on.nunique() < 3:
        return "Add each day's spends for 3 days, so the picture is worth trusting."
    return (f"On track. Keep {focus.lower()} under ₹{s['focus_target']:,.0f} "
            f"and move ₹{s['save']:,.0f} to your goal.")
