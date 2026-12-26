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


def leak_text(leak: dict) -> str:
    if leak["reason"] == "over usual":
        text = f"{rupees(leak['amount'])} more than your usual {rupees(leak['usual'])}"
    else:
        largest = leak["week"] - leak["amount"]
        text = (f"{leak['orders']} times, {rupees(leak['week'])} in all. Without the largest one "
                f"({rupees(largest)}), the others add up to {rupees(leak['amount'])}")
    return text + (f". Delivery fees you told me: {rupees(leak['fees'])}" if leak["fees"] else "") + "."


def step_text(step: dict) -> str:
    return f"{step['group']}: one time less. That is about {rupees(step['value'])}."


def last_step_text(result: dict) -> str:
    spent = f"{result['group']} went from {rupees(result['before'])} to {rupees(result['after'])}"
    if result["status"] == "lower":
        return f"Your step worked. {spent}."
    if result["status"] == "same":
        return f"{spent}. Keep this step, or choose another one."
    return f"Your step was {result['group'].lower()}. Too few days are logged to check it."


# ---- Tamil, for the voice ----

def review_script(facts: dict) -> str:
    """The same facts in the same order: win, last step, leaks, next step."""
    said = ["வணக்கம். இது உங்கள் ஞாயிறு கணக்கு."]
    if facts["partial"] and facts["days"]:
        said.append(f"இந்த வாரம் {count(facts['days'])} நாள் மட்டுமே பதிவு ஆனது. "
                    "அதனால் இது முழுக் கணக்கு இல்லை.")
    win = facts["win"]
    if win["kind"] == "down":
        said.append(f"முதலில் நல்ல செய்தி. {GROUP_TA[win['group']]} செலவு, வழக்கத்தை விட "
                    f"{tamil_number(win['amount'])} ரூபாய் குறைந்தது.")
    elif win["kind"] == "goal":
        said.append(f"முதலில் நல்ல செய்தி. உங்கள் இலக்குக்கு {tamil_number(win['amount'])} "
                    "ரூபாய் ஒதுக்கினீர்கள்.")
    elif win["days"] and not facts["partial"]:
        said.append(f"முதலில் நல்ல செய்தி. இந்த வாரம் {count(win['days'])} நாள் பதிவு செய்தீர்கள்.")
    last = facts["last_step"]
    if last and last["status"] == "lower":
        said.append(f"போன வாரம் நீங்கள் எடுத்த படி பலன் தந்தது. {GROUP_TA[last['group']]} செலவு, "
                    f"{tamil_number(last['before'])} ரூபாயில் இருந்து "
                    f"{tamil_number(last['after'])} ரூபாயாகக் குறைந்தது.")
    elif last and last["status"] == "same":
        said.append(f"{GROUP_TA[last['group']]} செலவு இன்னும் குறையவில்லை. "
                    "இதே படியைத் தொடரலாம், அல்லது வேறு படி எடுக்கலாம்.")
    if facts["leaks"]:
        said.append("பணம் அதிகம் போன இடங்கள்.")
        for leak in facts["leaks"]:
            name, amount = GROUP_TA[leak["group"]], tamil_number(leak["amount"])
            said.append(
                f"{name}. வழக்கத்தை விட {amount} ரூபாய் அதிகம்." if leak["reason"] == "over usual"
                else f"{name}. {count(leak['orders'])} முறை. மிகப் பெரிய ஒன்றைத் தவிர, "
                     f"மற்றவை {amount} ரூபாய்.")
    else:
        said.append("இந்த வாரம் பெரிய கசிவு எதுவும் இல்லை.")
    step = facts["step"]
    if step:
        said.append(f"அடுத்த வாரத்துக்கு ஒரே ஒரு படி. {GROUP_TA[step['group']]}, ஒரு முறை குறைவாக. "
                    f"அது சுமார் {tamil_number(step['value'])} ரூபாய்.")
    said.append("நன்றி. அடுத்த ஞாயிறு சந்திப்போம்.")
    return " ".join(said)


def saved_script(rows: list[dict]) -> str:
    items = [f"{CATEGORY_TA.get(r['category'], CATEGORY_TA['Other'])}, "
             f"{tamil_number(round(r['amount']))} ரூபாய்." for r in rows]
    return " ".join(["சேமித்தேன்.", *items])
