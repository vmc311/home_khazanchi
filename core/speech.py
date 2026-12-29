"""Puts the review facts into words: English for the screen, Tamil for the voice.

A Tamil speaker must check the sentences in this file. The numbers are written
as Tamil words, so the voice cannot misread digits.
"""
from core.ledger import rupees

ONES = ["", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது",
        "பத்து", "பதினொன்று", "பன்னிரண்டு", "பதிமூன்று", "பதினான்கு", "பதினைந்து",
        "பதினாறு", "பதினேழு", "பதினெட்டு", "பத்தொன்பது"]
TENS = [("", ""), ("", ""), ("இருபது", "இருபத்து"), ("முப்பது", "முப்பத்து"),
        ("நாற்பது", "நாற்பத்து"), ("ஐம்பது", "ஐம்பத்து"), ("அறுபது", "அறுபத்து"),
        ("எழுபது", "எழுபத்து"), ("எண்பது", "எண்பத்து"), ("தொண்ணூறு", "தொண்ணூற்று")]
HUNDREDS = [("", ""), ("நூறு", "நூற்று"), ("இருநூறு", "இருநூற்று"), ("முந்நூறு", "முந்நூற்று"),
            ("நானூறு", "நானூற்று"), ("ஐநூறு", "ஐநூற்று"), ("அறுநூறு", "அறுநூற்று"),
            ("எழுநூறு", "எழுநூற்று"), ("எண்ணூறு", "எண்ணூற்று"),
            ("தொள்ளாயிரம்", "தொள்ளாயிரத்து")]
# whole form, and the form used before more digits, share these beginnings
THOUSANDS = ["", "ஆயிர", "இரண்டாயிர", "மூன்றாயிர", "நான்காயிர", "ஐந்தாயிர", "ஆறாயிர",
             "ஏழாயிர", "எட்டாயிர", "ஒன்பதாயிர", "பத்தாயிர"]


def tamil_number(n: int) -> str:
    """Whole number below one crore, in Tamil words."""
    n = int(n)
    if not 0 <= n < 10_000_000:
        raise ValueError("number out of range")
    if n == 0:
        return "பூஜ்ஜியம்"
    parts = []
    lakh, n = divmod(n, 100_000)
    if lakh:
        parts.append(("ஒரு" if lakh == 1 else tamil_number(lakh)) + (" லட்சத்து" if n else " லட்சம்"))
    thousand, n = divmod(n, 1000)
    if thousand:
        end = "த்து" if n else "ம்"
        parts.append(THOUSANDS[thousand] + end if thousand <= 10
                     else f"{tamil_number(thousand)} ஆயிர{end}")
    hundred, n = divmod(n, 100)
    if hundred:
        parts.append(HUNDREDS[hundred][1 if n else 0])
    if n >= 20:
        ten, one = divmod(n, 10)
        parts.append(f"{TENS[ten][1]} {ONES[one]}" if one else TENS[ten][0])
    elif n:
        parts.append(ONES[n])
    return " ".join(parts)


def count(n: int) -> str:
    return "ஒரு" if n == 1 else tamil_number(n)


GROUP_TA = {
    "Food delivery": "உணவு டெலிவரி", "Quick commerce": "உடனடி மளிகை டெலிவரி",
    "Cabs": "கேப் பயணம்", "Eating out": "வெளியே சாப்பிடுவது", "Shopping": "ஷாப்பிங்",
    "Entertainment": "பொழுதுபோக்கு",
}
CATEGORY_TA = {
    "Groceries": "மளிகை", "Restaurants": "உணவகம்", "Transport": "போக்குவரத்து",
    "Fuel": "எரிபொருள்", "Baby": "குழந்தை செலவு", "Rent": "வாடகை", "EMI": "கடன் தவணை",
    "Utilities": "வீட்டுக் கட்டணம்", "Shopping": "ஷாப்பிங்", "Health": "மருத்துவம்",
    "Entertainment": "பொழுதுபோக்கு", "Travel": "பயணம்", "Education": "கல்வி",
    "Other": "மற்ற செலவு",
}


# ---- English, for the screen ----

def win_text(win: dict) -> str:
    if win["kind"] == "down":
        return f"{win['group']} was {rupees(win['amount'])} lower than usual."
    if win["kind"] == "goal":
        return f"You set aside {rupees(win['amount'])} for your goal."
    if win["days"] == 0:
        return "A new week starts now. One sentence is enough."
    return f"You logged {win['days']} of 7 days."


def habit_text(x: dict) -> str:
    """Many orders, but not extra."""
    return f"{x['orders']} orders, " + (f"{rupees(x['week'])} in all" if x["usual"] is None
                                        else "about your usual")


def last_step_text(result: dict) -> str:
    spent = f"{result['group']} went from {rupees(result['before'])} to {rupees(result['after'])}"
    if result["status"] == "lower":
        return f"Your step worked. {spent}."
    if result["status"] == "same":
        return f"{spent}. Keep this step, or choose another one."
    return f"Your step was {result['group'].lower()}. Too few days are logged to check it."


# ---- Tamil, for the voice ----

def review_parts(facts: dict, last_week: bool = False) -> list[dict]:
    """The spoken review, one line at a time: ta, en, and the card that the line is about.

    One good thing, the extra with its largest group, one step. Every amount is on the page too.
    last_week: the family opens the review after its Sunday."""
    week, next_week = ("போன வாரம்", "இந்த வாரம்") if last_week else ("இந்த வாரம்", "அடுத்த வாரம்")
    week_en, next_en = ("last week", "This week") if last_week else ("this week", "Next week")
    out = []

    def say(card: str, ta: str, en: str) -> None:
        out.append({"card": card, "ta": ta, "en": en})

    win = facts["win"]
    en = win_text(win)
    if win["kind"] == "down":
        ta = (f"நல்ல செய்தி. {GROUP_TA[win['group']]} செலவு, வழக்கத்தை விட "
              f"{tamil_number(win['amount'])} ரூபாய் குறைந்தது.")
        en = f"Good news. {en}"
    elif win["kind"] == "goal":
        ta = f"நல்ல செய்தி. உங்கள் இலக்குக்கு {tamil_number(win['amount'])} ரூபாய் ஒதுக்கினீர்கள்."
        en = f"Good news. {en}"
    else:
        ta = f"ஏழு நாளில் {count(win['days'])} நாள் பதிவு செய்தீர்கள்."
    say("win", f"வணக்கம். {ta}", f"Hello. {en}")

    leaks = facts["leaks"]
    if leaks:
        say("extra", f"{week}, வழக்கத்தை விட {tamil_number(extra(facts))} ரூபாய் கூடுதல் செலவு.",
            f"Extra {week_en}: {rupees(extra(facts))} more than usual.")
        name = leaks[0]["group"]
        if len(leaks) == 1:
            say("extra", f"அது முழுவதும் {GROUP_TA[name]}.", f"All of it is {name.lower()}.")
        else:
            say("extra", f"அதில் பெரியது, {GROUP_TA[name]}. {tamil_number(leaks[0]['amount'])} ரூபாய்.",
                f"The largest is {name.lower()}, {rupees(leaks[0]['amount'])}.")
    elif facts.get("new"):
        say("extra", "உங்கள் வழக்கமான செலவு இன்னும் தெரியவில்லை. அதற்கு இரண்டு வாரக் கணக்கு வேண்டும்.",
            "No usual week yet. It needs two earlier weeks.")
    else:
        say("extra", f"{week} பெரிய கூடுதல் செலவு எதுவும் இல்லை.", f"No large extra {week_en}.")

    if step := facts["step"]:
        say("step", f"{next_week}, {GROUP_TA[step['group']]} ஒரு முறை குறைவாக. "
                    f"சுமார் {tamil_number(step['value'])} ரூபாய். நன்றி.",
            f"{next_en}, {step['group'].lower()} one time less. About {rupees(step['value'])}. Thank you.")
    else:
        say("", "நன்றி. அடுத்த ஞாயிறு சந்திப்போம்.", "Thank you. See you next Sunday.")
    return out


def extra(facts: dict) -> int:
    """The one total that each page shows and the voice says."""
    return sum(x["amount"] for x in facts["leaks"])


def review_script(facts: dict, last_week: bool = False) -> str:
    """All spoken lines as one text."""
    return " ".join(p["ta"] for p in review_parts(facts, last_week))


def saved_script(rows: list[dict]) -> str:
    items = [f"{CATEGORY_TA.get(r['category'], CATEGORY_TA['Other'])}, "
             f"{tamil_number(round(r['amount']))} ரூபாய்." for r in rows]
    return " ".join(["சேமித்தேன்.", *items])
