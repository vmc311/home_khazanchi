"""Score Sarvam on 20 Tamil and English sentences. This uses Sarvam credit.

  python check_tamil.py                 text only: tests the expense reader
  python check_tamil.py voice_test      also tests your recordings, in both speech modes

Name the recordings 01.wav to 20.wav, in the order of the sentences below.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

from core import sarvam

# (sentence, [(amount, category, days ago)])
CASES = [
    ("auto ku 80 rupees", [(80, "Transport", 0)]),
    ("Swiggy la 450", [(450, "Restaurants", 0)]),
    ("auto ku 80, Swiggy la 450", [(80, "Transport", 0), (450, "Restaurants", 0)]),
    ("nethu petrol 2000 potten", [(2000, "Fuel", 1)]),
    ("Blinkit la milk and bread 312", [(312, "Groceries", 0)]),
    ("kaaikari 120 cash", [(120, "Groceries", 0)]),
    ("diaper vaanginen 899", [(899, "Baby", 0)]),
    ("current bill aayirathu irunooru", [(1200, "Utilities", 0)]),
    ("vaadagai 25000 kuduthen", [(25000, "Rent", 0)]),
    ("Uber la 280 aachu", [(280, "Transport", 0)]),
    ("padam ticket rendu, total 500", [(500, "Entertainment", 0)]),
    ("marundhu 640", [(640, "Health", 0)]),
    ("shoes 1299, illa illa 1199", [(1199, "Shopping", 0)]),
    ("Zepto la 260, delivery 30 sethu 290", [(290, "Groceries", 0)]),
    ("munthaanethu dinner 1500", [(1500, "Restaurants", 2)]),
    ("school fees onnara latcham", [(150000, "Education", 0)]),
    ("naalaikku 500 kudukkanum", []),
    ("Swiggy la order pannala", []),
    ("tea 20, bus 15, saapadu 90",
     [(20, "Restaurants", 0), (15, "Transport", 0), (90, "Restaurants", 0)]),
    ("car EMI 12500 katten", [(12500, "EMI", 0)]),
]


def expected(case, today):
    return sorted((float(a), c, (today - timedelta(days=d)).isoformat()) for a, c, d in case)


def matches(result, case, today) -> bool:
    got = sorted((float(r["amount"]), r["category"], r["spent_on"]) for r in result.rows)
    return result.status != "failed" and got == expected(case, today)


def score(label, texts, today):
    right = invented = 0
    for number, ((sentence, case), text) in enumerate(zip(CASES, texts), 1):
        if text is None:
            continue
        result = sarvam.parse_expenses(text, today)
        ok = matches(result, case, today)
        right += ok
        invented += bool({r["amount"] for r in result.rows} - {a for a, *_ in case})
        print(f"{'ok ' if ok else 'BAD'} {number:2} {sentence}")
        if not ok:
            print(f"       heard: {text}\n       got:   {result.status} {result.rows}")
    tested = sum(t is not None for t in texts)
    print(f"{label}: {right} of {tested} right, {invented} with a wrong amount\n")


if __name__ == "__main__":
    load_dotenv()
    day = date.today()
    score("Text", [s for s, _ in CASES], day)
    if len(sys.argv) > 1:
        files = [Path(sys.argv[1]) / f"{i:02}.wav" for i in range(1, len(CASES) + 1)]
        for mode in ("translate", "codemix"):
            score(f"Voice, {mode}", [
                sarvam.transcribe(f.read_bytes(), mode) if f.exists() else None
                for f in files], day)
        print("Put the better mode in STT_MODE in config.py.")
