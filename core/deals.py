"""Checked deals. A person checks each price and source. Python compares it with the book.

A deal appears only if the family already pays for that thing. The app can also say that a deal
does not pay. It gets no commission, so no deal has a reason to win.
"""
import math
from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

from core.ledger import rupees

FRESH_DAYS = 30                # an older price is not shown, because it can be wrong
LOOK_BACK = 30
QUIET_DAYS = 90                # "not for us" hides a deal for this long


@dataclass(frozen=True)
class Deal:
    key: str
    name: str
    category: str
    words: tuple[str, ...]     # how this shop appears in the book
    rule: str                  # yearly, orders, credit or info
    price: int                 # what the family pays at once
    days: int                  # how long that lasts
    now_price: int = 0         # the plan that they must pay today, for a yearly deal
    now_days: int = 30
    percent: int = 0
    floor: int = 0             # the smallest order that counts
    fine_print: tuple[str, ...] = ()
    steps: tuple[str, ...] = ()
    open_url: str = ""
    source: str = ""
    source_url: str = ""
    official: bool = False     # False: a news page or a guide, so the family must check the price
    checked: date = date(2026, 12, 26)


# To check a price again: open the source, correct the numbers, then change `checked`.
# Never change only the date.
DEALS = (
    Deal("jiohotstar-year", "JioHotstar Super, paid by the year", "Entertainment",
         ("hotstar", "ஹாட்ஸ்டார்"), "yearly", 1099, 365, 149, 30,
         fine_print=("An old subscriber can have a different price.",),
         steps=("Open JioHotstar and look at your plan.",
                "Check that the yearly Super plan still costs ₹1,099.",
                "Turn off the monthly autopay first, so you do not pay twice.",
                "Pay for the year when your monthly plan ends."),
         open_url="https://www.hotstar.com/in",
         source="Business Today, 20 January 2026",
         source_url="https://www.businesstoday.in/technology/news/story/jiohotstar-adds-rs-79-"
                    "monthly-plan-raises-quarterly-and-annual-prices-511647-2026-01-20"),
    Deal("jio-year", "Jio recharge for one year", "Utilities", ("jio", "ஜியோ"), "yearly",
         3599, 365, 349, 28,
         fine_print=("The data for each day can differ from your pack.",),
         steps=("Open the Jio app and look for the ₹3,599 plan.",
                "Check that it still gives 365 days.",
                "Recharge when your current pack ends."),
         open_url="https://www.jio.com",
         source="KK World price list, December 2026",
         source_url="https://kkworld.in/best-jio-recharge-plan/"),
    Deal("prime-year", "Amazon Prime, paid by the year", "Entertainment",
         ("amazon prime", "prime video"), "yearly", 1499, 365, 299, 30,
         steps=("Open Amazon and look at your Prime plan.",
                "Check that the yearly plan still costs ₹1,499.",
                "Turn off the monthly plan first, so you do not pay twice."),
         open_url="https://www.amazon.in/prime",
         source="Amazon.in help page", official=True,
         source_url="https://www.amazon.in/gp/help/customer/display.html?nodeId=G6RZ3AA6NQMCKYEM"),
    Deal("swiggy-one", "Swiggy One", "Restaurants", ("swiggy", "instamart", "ஸ்விக்கி", "ஸ்விகி"),
         "orders", 299, 90, floor=199,
         fine_print=("Swiggy shows a different price to each user.",
                     "It pays only if you do not order more often because of it."),
         steps=("Open Swiggy and find Swiggy One in your account.",
                "Look at the price that Swiggy shows you, and type it here.",
                "Turn off auto-renew after you join."),
         open_url="https://www.swiggy.com",
         source="GrabOn plan list, 2026", source_url="https://www.grabon.in/swiggy-coupons/"),
    Deal("uber-one", "Uber One", "Transport", ("uber", "உபர்", "ஊபர்"), "credit", 149, 30,
         percent=10,
         fine_print=("You get credits for later rides, not cash. They end after 60 days.",
                     "One trip gives ₹150 at most. Intercity and rentals give only 1%."),
         steps=("Open Uber and find Uber One in your account.",
                "Check that it still costs ₹149 a month.",
                "Set a reminder to cancel it if you ride less."),
         open_url="https://www.uber.com/in/en/uber-one/",
         source="Uber India", source_url="https://www.uber.com/in/en/uber-one/", official=True),
    Deal("jan-aushadhi", "Jan Aushadhi medicine shops", "Health", (), "info", 0, 0,
         fine_print=("Ask your doctor or pharmacist before you change a medicine.",
                     "Not every medicine is in stock."),
         steps=("Take the prescription to a Jan Aushadhi Kendra.",
                "Ask if they have the same medicine in the same strength.",
                "If they do not, buy it from your usual shop. Do not wait for medicine."),
         open_url="https://janaushadhi.gov.in",
         source="Government of India, PIB", official=True,
         source_url="https://pib.gov.in/PressReleasePage.aspx?PRID=2288771"),
)


@dataclass
class Match:
    """verdict: saves, depends, costs (it does not pay for this family) or info."""
    deal: Deal
    verdict: str
    headline: str
    facts: list[str] = field(default_factory=list)
    yearly: int = 0            # what the family keeps in a year, only for "saves"
    bars: tuple[tuple[str, int], ...] = ()     # two amounts to compare: what it is, rupees
    orders: int = 0            # orders in the last 30 days that count, only for "orders"


def fresh(deal: Deal, today: date) -> bool:
    return (today - deal.checked).days <= FRESH_DAYS


def _mine(deal: Deal, expenses: pd.DataFrame) -> pd.DataFrame:
    if not deal.words:
        return expenses[expenses.category == deal.category]
    shop = expenses.merchant.fillna("").str.casefold()
    return expenses[shop.map(lambda s: any(w in s for w in deal.words)).astype(bool)]


def _since(rows: pd.DataFrame, today: date, days: int) -> pd.DataFrame:
    return rows[(rows.spent_on > (today - timedelta(days=days)).isoformat())
                & (rows.spent_on <= today.isoformat())]


def match(deal: Deal, expenses: pd.DataFrame, today: date,
          price: float | None = None) -> Match | None:
    """Compare one deal with what the family paid. None if they do not pay for this thing."""
    price = price or deal.price
    rows = _mine(deal, expenses)
    if deal.rule == "yearly":
        # the exact price tells us that they have this plan, and not another one
        rows = _since(rows, today, 45)
        rows = rows[rows.amount == deal.now_price]
        if rows.empty:
            return None
        now = round(deal.now_price * 365 / deal.now_days)
        if deal.now_days == 30:
            now = deal.now_price * 12
        keep = now - round(price)
        if keep <= 0:
            return None
        return Match(deal, "saves", f"{rupees(keep)} less in a year", [
            f"You pay {rupees(deal.now_price)} each time now. That is {rupees(now)} in a year.",
            f"The yearly plan costs {rupees(price)}, paid at once.",
            f"It pays only if you would keep the old plan for {math.ceil(price / deal.now_price)} "
            "payments or more."], keep,
            ((f"A year now, {rupees(deal.now_price)} each time", now),
             ("A year with the deal, paid at once", round(price))))

    rows = _since(rows, today, LOOK_BACK)
    if rows.empty:
        return None
    if deal.rule == "orders":
        orders = int((rows.amount >= deal.floor).sum())
        if not orders:
            return None
        each = price / deal.days * LOOK_BACK / orders
        times = "order" if orders == 1 else "orders"
        return Match(deal, "depends", f"It pays if delivery costs you more than {rupees(round(each))}",
                     [f"{orders} {times} of {rupees(deal.floor)} or more in the last 30 days.",
                      f"At {rupees(price)} for 3 months, that is {rupees(round(each))} for each order.",
                      "Look at the delivery fee on your last bill, and compare."], orders=orders)
    if deal.rule == "credit":
        spent = rows.amount.sum()
        back = round(spent * deal.percent / 100)
        facts = [f"You paid {rupees(round(spent))} in the last 30 days.",
                 f"Credits of up to {deal.percent}% give back {rupees(back)} at most."]
        bars = (("The fee for a month", round(price)), ("Credits back, at most", back))
        if back <= price:
            need = round(price * 100 / deal.percent)
            return Match(deal, "costs", "It does not pay for you now", [
                *facts, f"It costs {rupees(price)} a month, so you need rides of more than "
                        f"{rupees(need)} a month."], bars=bars)
        return Match(deal, "depends", f"Up to {rupees(back - round(price))} a month in credits", [
            *facts, f"It costs {rupees(price)} a month."], bars=bars)
    return Match(deal, "info", "Many medicines cost 50% to 80% less",
                 ["That is the government's figure against branded medicines.",
                  "Your own saving depends on the medicine, so the app does not guess it."])


def hidden(answers: dict[str, dict], today: date) -> set[str]:
    """Deals that the family took, or does not want for now."""
    return {k for k, a in answers.items() if a["answer"] == "taken"
            or (today - date.fromisoformat(a["day"])).days < QUIET_DAYS}


ORDER = {"saves": 0, "depends": 1, "info": 2, "costs": 3}


def find(expenses: pd.DataFrame, answers: dict[str, dict], today: date,
         prices: dict[str, float] | None = None, deals=DEALS) -> list[Match]:
    """The deals that touch this family's own spending, the surest saving first."""
    skip = hidden(answers, today)
    got = [match(d, expenses, today, (prices or {}).get(d.key)) for d in deals
           if d.key not in skip and fresh(d, today)]
    return sorted((m for m in got if m), key=lambda m: (ORDER[m.verdict], -m.yearly))


def stale(today: date, deals=DEALS) -> int:
    return sum(not fresh(d, today) for d in deals)


def paid_twice(expenses: pd.DataFrame, answers: dict[str, dict], today: date,
               deals=DEALS) -> list[str]:
    """The family moved to a yearly plan, but the old payment still came."""
    out = []
    for d in deals:
        a = answers.get(d.key)
        if d.rule != "yearly" or not a or a["answer"] != "taken":
            continue
        rows = _mine(d, expenses)
        rows = rows[(rows.spent_on > a["day"]) & (rows.amount == d.now_price)]
        if not rows.empty:
            out.append(f"{d.name}: the old payment of {rupees(d.now_price)} came again on "
                       f"{date.fromisoformat(rows.spent_on.max()):%d %b}. "
                       "Check that its autopay is off.")
    return out


def about(item: str, merchant: str, today: date, deals=DEALS) -> Deal | None:
    """A checked deal for the thing or the shop that the family asks about."""
    text = f"{item} {merchant}".casefold()
    return next((d for d in deals if d.words and fresh(d, today)
                 and any(w in text for w in d.words)), None)
