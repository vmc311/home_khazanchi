"""Read a plain question with fixed words. No model: Python finds the price, spend and months."""
import calendar
import re

WORDS = {"Restaurants": "restaurant food eating swiggy zomato dining", "Groceries": "grocer vegetable milk",
         "Transport": "transport cab auto uber ola ride", "Fuel": "fuel petrol diesel",
         "Health": "health medic doctor hospital", "Shopping": "shopping clothes gift",
         "Family": "parent family", "EMI": "emi loan", "Utilities": "bill utilit electric recharge",
         "Travel": "travel trip", "Entertainment": "entertain movie cinema"}
UNITS = {"k": 1000, "thousand": 1000, "lakh": 100000, "lakhs": 100000}


def read(text: str) -> dict:
    low = text.lower()
    price = 0
    for number, unit in re.findall(r"(?<![a-z\d])(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|thousand|k)?(?![a-z\d])", low):
        value = int(float(number.replace(",", "")) * UNITS.get(unit, 1))
        if value >= 100 and not 2020 <= value <= 2030:
            price = max(price, value)
    month = next((i for i in range(1, 13) if re.search(
        rf"\b({calendar.month_name[i].lower()}|{calendar.month_abbr[i].lower()})\b", low)
        and (i != 5 or "in may" in low)), None)
    category = next((c for c, w in WORDS.items() if any(re.search(rf"\b{x}", low) for x in w.split())), None)
    buying = bool(re.search(r"\b(buy|afford|purchase|kharid|vaang)", low))
    kind = "cut" if re.search(r"\b(cut|reduce|save on)", low) else "buy" if buying else "spend"
    item = re.sub(r"(?i)\b(can|could|should|we|i|buy|afford|purchase|a|an|the|for|at|of|in|rs|rupees|now)\b|₹|[?.]|\d[\d,]*\s*(lakhs?|thousand|k\b)?", " ", text)
    for i in range(1, 13):
        item = re.sub(rf"(?i)\b{calendar.month_name[i]}\b", " ", item)
    return {"kind": kind, "price": price, "month": month, "category": category,
            "item": " ".join(item.split()) if kind == "buy" else ""}
