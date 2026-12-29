import json
import sqlite3
from datetime import date, time, timedelta
from types import SimpleNamespace
from types import SimpleNamespace as NS

import pytest

from ui import parts
from core import advisor, books, daily, db, demo, ledger, plan, reminder, review, sarvam, speech

TODAY = date(2026, 12, 27)          # a Sunday
MON = date(2026, 12, 21)


def row(day, amount, category="Restaurants", merchant="Swiggy", **more):
    return {"spent_on": day.isoformat(), "amount": amount, "category": category,
            "merchant": merchant, **more}


def reply(*items):
    return json.dumps({"expenses": list(items)})


ITEM = {"amount": 80, "category": "Transport", "merchant": "", "spent_on": "2026-12-25",
        "note": "auto", "fee": 0}


# ---- reading the model reply ----

def test_clean_statuses():
    assert sarvam.clean(reply(ITEM), TODAY).status == "ok"
    assert sarvam.clean(reply(), TODAY).status == "none"
    assert sarvam.clean(reply(ITEM)[:-20], TODAY).status == "failed"
    assert sarvam.clean("", TODAY).status == "failed"
    assert sarvam.clean('{"expenses": null}', TODAY).status == "failed"


def test_clean_corrects_bad_fields():
    got = sarvam.clean(reply({**ITEM, "category": "Pets", "spent_on": "2027-01-05", "fee": 500},
                             {**ITEM, "amount": -5}), TODAY).rows
    assert len(got) == 1
    assert got[0]["category"] == "Other"
    assert got[0]["spent_on"] == TODAY.isoformat()
    assert got[0]["fee"] is None


@pytest.mark.parametrize("second, status", [("stop", "ok"), ("length", "failed")])
def test_cut_reply_gets_one_more_try(monkeypatch, second, status):
    limits = []

    def completions(**kw):
        limits.append(kw["max_tokens"])
        end = "length" if len(limits) == 1 else second
        return NS(choices=[NS(finish_reason=end, message=NS(content=reply(ITEM)))])

    monkeypatch.setattr(sarvam, "client", lambda: NS(chat=NS(completions=completions)))
    assert sarvam.parse_expenses("x", TODAY).status == status
    assert limits == [2000, 4000]


def test_bill_job(monkeypatch):
    states = iter(["running", "completed"])
    api = NS(parse=lambda **k: NS(job_id="1"), get_status=lambda i: NS(status=next(states)),
             get_results=lambda i: NS(documents=[NS(pages=[NS(blocks=[NS(text="Total 312")])])]))
    monkeypatch.setattr(sarvam, "client", lambda: NS(doc_ai=api))
    monkeypatch.setattr(sarvam.time, "sleep", lambda s: None)
    monkeypatch.setattr(sarvam, "parse_expenses",
                        lambda text, today, bill: sarvam.ParseResult([{"text": text}], "ok"))
    assert sarvam.read_bill(b"x", "image/jpeg", TODAY).rows == [{"text": "Total 312"}]


# ---- the book ----

def test_old_book_keeps_its_rows(book):
    with sqlite3.connect(book) as con:
        con.execute("CREATE TABLE expenses (id INTEGER PRIMARY KEY, spent_on TEXT, amount REAL, "
                    "category TEXT, merchant TEXT, note TEXT, source TEXT, member TEXT, "
                    "ledger TEXT, private INTEGER)")
        for ledger, private in (("Home", 0), ("Home", 1), ("Business", 0)):
            con.execute("INSERT INTO expenses VALUES (NULL,'2026-12-20',100,'Fuel','','','text',"
                        "'Anjali',?,?)", (ledger, private))
    con.close()
    assert len(db.load(book)) == 1
    assert len(db.load(book)) == 1          # the second opening changes nothing
    assert db.hidden_count(book) == 2


def test_edit_delete_undo(book):
    one = db.add([row(MON, 100)], "text", "Asha", book)[0]
    db.update(one, {"amount": 250, "id": 99}, book)
    assert db.load(book).amount.tolist() == [250]
    db.soft_delete(one, book)
    assert db.load(book).empty
    db.restore(one, book)
    assert db.load(book).id.tolist() == [one]


def test_goal_total(book):
    db.add_goal_move(2000, TODAY, "Asha", book)
    goal = {"saved": 12000, "target": 60000, "months": 24}
    assert plan.goal_total(goal, db.goal_moves(book)) == 14000
    assert plan.goal_per_month(goal) == 2000
    db.undo_goal_move(book)
    assert db.goal_moves(book) == []


def test_visitors_get_separate_files(monkeypatch):
    a, b = books.new_token(), books.new_token()
    assert len({books.path_for(t, d) for t in (a, b) for d in (True, False)}) == 4
    for bad in ("../../etc/passwd", "", None, "a" * 21, a + "\n"):
        with pytest.raises(ValueError):
            books.path_for(bad, False)
    monkeypatch.setenv("LOCAL_MODE", "1")
    assert books.path_for(a, False) == "expenses.db"
    assert books.path_for(a, True) != "expenses.db"


# ---- review rules ----

def facts(book, rows, monday=MON, **kw):
    db.add(rows, "text", "Asha", book)
    return review.facts(db.load(book), monday, {"cut": 15}, **kw)


def test_groups():
    assert review.group_of("Groceries", "Swiggy Instamart") == "Quick commerce"
    assert review.group_of("Restaurants", "Swiggy") == "Food delivery"
    assert review.group_of("Restaurants", "", "zomato order") == "Food delivery"
    assert review.group_of("Groceries", "Coca Cola") is None       # "ola" is not Ola
    assert review.group_of("Transport", "OLA") == "Cabs"
    assert review.group_of("Rent", "") is None


def test_review_week():
    assert review.review_week(TODAY) == MON
    assert review.review_week(TODAY - timedelta(days=1)) == MON - timedelta(weeks=1)
    assert review.review_week(TODAY + timedelta(days=1)) == MON


def test_empty_book(book):
    got = review.facts(db.load(book), MON, {})
    assert (got["leaks"], got["range"], got["step"], got["days"]) == ([], None, None, 0)
    assert speech.review_script(got)


def test_first_week_has_a_habit_and_no_extra(book):
    got = facts(book, [row(MON + timedelta(days=i), a) for i, a in enumerate((300, 400, 500))])
    assert got["leaks"] == [] and got["new"]
    assert [(x["orders"], x["week"], x["usual"]) for x in got["often"]] == [(3, 1200, None)]
    assert got["range"] is None
    assert got["partial"]
    assert got["win"] == {"kind": "days", "days": 3}


def test_rent_is_never_extra(book):
    got = facts(book, [row(MON + timedelta(days=i), 25000, "Rent", "") for i in range(4)])
    assert got["leaks"] == got["often"] == []


def test_missed_days_are_not_a_win(book):
    old = [row(MON - timedelta(weeks=w), 800, "Shopping", "") for w in (1, 2, 3)]
    got = facts(book, old + [row(MON, 60, "Groceries", "")])
    assert got["win"]["kind"] == "days"


def test_quiet_days_count(book):
    quiet = {(MON + timedelta(days=i)).isoformat() for i in (1, 2, 3)}
    got = facts(book, [row(MON, 100)], quiet=quiet)
    assert got["days"] == 4 and not got["partial"]


def test_step_is_checked_next_week(book):
    days = [row(MON + timedelta(days=i), 50, "Groceries", "") for i in range(4)]
    got = facts(book, [*days, row(MON, 300)], previous={"group": "Food delivery", "before": 900})
    assert got["last_step"] == {"group": "Food delivery", "before": 900, "after": 300,
                                "status": "lower"}


def test_month_boundary(book):
    monday = date(2026, 11, 30)
    got = facts(book, [row(monday + timedelta(days=i), 200) for i in range(3)], monday=monday)
    assert got["often"][0]["week"] == 600


@pytest.mark.parametrize("today", [TODAY + timedelta(days=i) for i in range(-3, 8)])
def test_demo_story_is_the_same_on_any_day(book, today):
    demo.build(book, today)
    week = review.review_week(today)
    got = review.facts(db.load(book), week, demo.FAMILY, moves=db.goal_moves(book),
                       previous=db.load_step(week - timedelta(weeks=1), book))
    assert [(x["group"], x["amount"]) for x in got["leaks"]] == [
        ("Food delivery", 755), ("Quick commerce", 560), ("Cabs", 425)]
    assert got["win"]["group"] == "Shopping"
    assert got["last_step"]["status"] == "lower"
    assert got["range"]["low"] < got["range"]["high"] < got["group_total"]
    assert max(db.load(book).spent_on) <= today.isoformat()


def test_script_says_every_number(book):
    demo.build(book, TODAY)
    got = review.facts(db.load(book), MON, demo.FAMILY,
                       previous=db.load_step(MON - timedelta(weeks=1), book))
    script = speech.review_script(got)
    numbers = [got["win"]["amount"], 1740, got["leaks"][0]["amount"], got["step"]["value"]]
    assert all(speech.tamil_number(n) in script for n in numbers)
    assert not any(c.isdigit() or c == "₹" for c in script)
    assert len(script) < 350                 # about 20 seconds


def test_nudge_counts_seven_days(book):
    db.add([row(TODAY - timedelta(days=d), 100) for d in (0, 1, 2, 6, 7)], "text", "A", book)
    assert review.delivery_orders(db.load(book), TODAY) == (4, 400.0)
    db.add_nudge("delivery", TODAY - timedelta(days=6), book)
    assert db.nudged_recently("delivery", TODAY, book)
    assert not db.nudged_recently("delivery", TODAY + timedelta(days=1), book)


def test_missed_days(book):
    db.add([row(TODAY - timedelta(days=3), 100)], "text", "A", book)
    df = db.load(book)
    assert review.missed_days(df, set(), TODAY) == 2
    assert review.missed_days(df, {(TODAY - timedelta(days=1)).isoformat()}, TODAY) == 0


def test_tamil_numbers():
    assert speech.tamil_number(80) == "எண்பது"
    assert speech.tamil_number(1040) == "ஆயிரத்து நாற்பது"
    assert speech.tamil_number(150000) == "ஒரு லட்சத்து ஐம்பது ஆயிரம்"
    assert len({speech.tamil_number(n) for n in range(12000)}) == 12000


def test_calendar_uses_india_time():
    text = reminder.calendar(time(21, 0), time(19, 0), date(2026, 12, 26))
    assert "DTSTART:20261227T153000Z" in text      # 9 PM in India
    assert "DTSTART:20261227T133000Z" in text      # the next Sunday, 7 PM in India


# ---- the entries page ----

def account(name, book, kind="bank", opening=0.0):
    return db.save_account({"name": name, "kind": kind, "last4": "", "holder": "Asha",
                            "opening": opening}, book)


def test_balances_and_totals(book):
    bank, card = account("Bank", book, opening=1000), account("Card", book, "card")
    day = MON.isoformat()
    db.add([
        {"kind": "income", "amount": 5000, "spent_on": day, "category": "Salary",
         "account_id": bank},
        {"kind": "expense", "amount": 700, "spent_on": day, "category": "Fuel",
         "account_id": card},
        {"kind": "transfer", "amount": 500, "spent_on": day, "account_id": bank,
         "to_account_id": card},
        {"kind": "transfer", "amount": 200, "spent_on": day, "account_id": bank,
         "to_member": "Rahul"},
        {"kind": "expense", "amount": 50, "spent_on": day, "category": "Other"},
    ], "text", "Asha", book)
    entries = db.load_entries(book)
    assert ledger.balances(entries, db.accounts(book)) == {bank: 5300, card: -200}
    assert ledger.totals(entries) == {"expense": 750, "income": 5000}
    assert db.load(book).amount.sum() == 750            # the review sees expenses only
    assert len(ledger.search(entries, account=card)) == 2
    assert len(ledger.search(entries, "fuel asha")) == 1
    assert not db.delete_account(bank, book)


def test_recurring_never_adds_twice(book):
    entry = {"kind": "expense", "amount": 22000, "category": "Rent", "member": "Asha"}
    db.save_recurring({"freq": "monthly", "day": 5, "start": "2026-11-01", "active": True,
                       "entry": entry}, book)
    assert db.run_recurring(TODAY, book) == 2           # 5 Nov and 5 Dec
    assert db.run_recurring(TODAY, book) == 0
    gone = int(db.load(book).id[0])
    db.soft_delete(gone, book)
    with sqlite3.connect(book) as con:                  # as if the partner's visit overlapped
        con.execute("UPDATE recurring SET done_until = NULL")
    con.close()
    assert db.run_recurring(TODAY, book) == 0           # a deleted one does not come back
    assert db.run_recurring(date(2027, 1, 5), book) == 1


def test_automatic_entries_are_not_logged_days(book):
    db.save_recurring({"freq": "daily", "day": None, "start": MON.isoformat(), "active": True,
                       "entry": {"amount": 60, "category": "Groceries", "member": "Asha"}}, book)
    assert db.run_recurring(TODAY, book) == 7
    df = db.load(book)
    assert review.days_logged(df, set(), MON) == 0
    assert review.days_to_insights(df, set()) == 4


def test_missing_fields():
    assert ledger.missing({"kind": "expense", "amount": None}, []) == ["amount"]
    assert ledger.missing({"kind": "expense", "amount": 5}, []) == []
    same = {"kind": "transfer", "amount": 5, "account_id": 1, "to_account_id": 1}
    assert ledger.missing(same, []) == ["to account or person"]
    assert ledger.missing({**same, "to_account_id": 2}, []) == []


def test_income_and_transfer_are_read():
    got = sarvam.clean(reply(
        {**ITEM, "kind": "income", "category": "Salary", "amount": 50000},
        {**ITEM, "kind": "income", "category": "Fuel"},
        {**ITEM, "kind": "transfer", "account": "Bank", "to_member": "Rahul"},
        {**ITEM, "kind": "expense", "category": "Pets"}), TODAY,
        ["Fuel", "Pets", "Salary"]).rows
    assert [(r["kind"], r["category"]) for r in got] == [
        ("income", "Salary"), ("income", "Other income"), ("transfer", ""), ("expense", "Pets")]
    assert got[2]["to_member"] == "Rahul"


def test_indian_grouping_and_months():
    assert ledger.rupees(150000) == "₹1,50,000"
    assert ledger.rupees(-425.5) == "−₹425.50"
    assert ledger.shift("2026-01", -1) == "2025-12"
    assert ledger.shift("2026-12", 1) == "2027-01"


def test_upcoming_bills():
    def r(day, kind="expense", **more):
        return {"active": True, "freq": "monthly", "day": day, "start": "2026-11-01", **more,
                "entry": {"kind": kind, "amount": day, "category": "Rent"}}
    got = ledger.upcoming([r(27), r(1), r(5, "income"), r(28), r(9, active=False)], TODAY)
    assert [x["day"].isoformat() for x in got] == ["2026-12-28", "2027-01-01", "2027-01-27"]


def test_drawn_parts():
    assert parts.ticks(0).count("on") == 0
    assert parts.ticks(0.001).count('class="on"') == 1
    assert parts.ticks(7).count('class="on"') == 40
    drawn = parts.coins([("a", 0), ("b", 10), ("c", 1000)])
    assert drawn.count("<img") == 3 and "nan" not in drawn
    assert "<script" not in parts.calendar_cards(
        [{"day": TODAY, "amount": 1, "name": "<script>x</script>"}])


# ---- ask before you buy ----

GOAL = {"name": "School fund", "target": 60000, "saved": 12000, "months": 24}


def ask(book, amount=4000.0, category="Shopping", merchant="Croma", item="headphones", bills=()):
    return advisor.answer(item, {"amount": amount, "category": category, "merchant": merchant},
                          db.load(book), GOAL, list(bills), TODAY)


def test_ask_facts(book):
    db.add([row(TODAY - timedelta(days=40), 1500, "Shopping", "Croma", note="headphones")],
           "text", "Asha", book)
    got = ask(book, bills=[{"day": TODAY + timedelta(days=6), "amount": 22000, "name": "Rent"},
                           {"day": TODAY + timedelta(days=9), "amount": 5, "name": "Late"}])
    text = " ".join(f["text"] for f in got.facts)
    assert "2 months" in text and "₹22,000" in text and "₹1,500" in text and "40 days ago" in text
    assert "Late" not in text and len(got.facts) == 3
    assert not advisor.problem(advisor.fixed_script(got.facts), got.facts)


def test_needs_are_never_slowed_down(book):
    assert ask(book, 640.0, "Health", "", "medicine").kind == "need"
    assert ask(book, 900.0, "Groceries", "Rice shop", "rice").kind == "need"
    assert ask(book, 900.0, "Groceries", "Blinkit", "snacks").kind == "want"
    assert ask(book, None).kind == "price"


def test_wording_check():
    facts = [advisor.about_goal(4000, GOAL)]
    good = "இது [GOAL_TIME] சேமிப்புக்குச் சமம். முடிவு உங்களுடையது."
    assert advisor.safe_script(good, facts) == (good, "")
    for bad in ("", "இது நல்லது.", "[PRICE] அதிகம்.", good + " 500 ரூபாய்.", good + good,
                "[GOAL_TIME] வீண் செலவு.", good + " நூறு ரூபாய்.", "This is [GOAL_TIME].",
                good + " ₹", good + " [goal"):
        script, why = advisor.safe_script(bad, facts)
        assert why and script == advisor.fixed_script(facts), bad
    spoken = advisor.fill(good, facts, voice=True)
    assert "[" not in spoken and "இரண்டு மாத" in spoken


def test_intents_are_read():
    def read(intent, *items, item=""):
        return sarvam.clean(json.dumps({"intent": intent, "item": item,
                                        "expenses": list(items)}), TODAY)
    got = read("ask", {**ITEM, "amount": 0, "spent_on": "2020-01-01"}, item="headphones")
    assert (got.intent, got.item, got.rows[0]["amount"]) == ("ask", "headphones", None)
    assert got.rows[0]["spent_on"] == TODAY.isoformat()
    assert read("ask").rows[0]["amount"] is None
    assert read("advice", ITEM).rows == []          # an entry cannot hide in another intent
    assert read("nonsense", ITEM).intent == "log"


def test_evening_line(book):
    assert "Nothing logged" in daily.line(db.load(book), set(), TODAY)[0]
    assert "No spend" in daily.line(db.load(book), {TODAY.isoformat()}, TODAY)[0]
    db.add([row(TODAY, 450), row(TODAY, 80, "Transport", "Auto")], "text", "A", book)
    text, tamil = daily.line(db.load(book), set(), TODAY)
    assert text == "Today: ₹530 in 2 expenses. The largest was Swiggy, ₹450."
    assert "ஐநூற்று முப்பது" in tamil


def test_meter_counts_the_cost(monkeypatch):
    usage = SimpleNamespace(prompt_tokens=1000, completion_tokens=400)
    reply_ = SimpleNamespace(usage=usage, choices=[SimpleNamespace(
        finish_reason="stop", message=SimpleNamespace(content=reply(ITEM)))])
    monkeypatch.setattr(sarvam, "client", lambda: SimpleNamespace(
        chat=SimpleNamespace(completions=lambda **k: reply_)))
    lines = []
    mark = sarvam.METER.set(lines)
    sarvam.parse_expenses("x", TODAY)
    sarvam.METER.reset(mark)
    assert lines[0]["call"] == "read" and abs(lines[0]["rupees"] - 0.02) < 1e-9


def test_an_amount_with_an_empty_list_is_asked_once_more(monkeypatch):
    import json
    row = {"amount": 60, "category": "Groceries", "merchant": "", "spent_on": "2025-12-28"}
    replies = [{"intent": "log", "item": "", "expenses": []}, {"intent": "log", "item": "", "expenses": [row]}]
    monkeypatch.setattr(sarvam, "_chat", lambda *a: (json.dumps(replies.pop(0)), "stop"))
    got = sarvam.parse_expenses("haalu 60", date(2026, 12, 29))
    assert [(r["amount"], r["spent_on"]) for r in got.rows] == [(60, "2026-12-28")] and not replies


@pytest.mark.parametrize("text, code", [
    ("Swiggy li eshtu?", "kn"), ("ಹಾಲು 60", "kn"), ("Swiggy la evvalavu?", "ta"), ("aaj doodh 60", "hi")])
def test_the_language_is_found_from_the_words(text, code, monkeypatch):
    from core import lang
    monkeypatch.setattr(lang.st, "session_state", {})
    lang.typed(text)
    assert lang.current() == code


@pytest.mark.parametrize("text, spoken", [
    ("₹450", "ನಾನೂರ 50 ರೂಪಾಯಿ"), ("650 ರೂಪಾಯಿ.", "ಆರುನೂರ 50 ರೂಪಾಯಿ."), ("₹1,450,", "1 ಸಾವಿರದ ನಾನೂರ 50 ರೂಪಾಯಿ,"),
    ("₹400, ₹80", "400 ರೂಪಾಯಿ, 80 ರೂಪಾಯಿ"), ("205", "ಇನ್ನೂರ 5"), ("2.0 1.4", "2.0 1.4"),
    ("₹3,06,365", "3 ಲಕ್ಷದ 6 ಸಾವಿರದ ಮುನ್ನೂರ 65 ರೂಪಾಯಿ")])
def test_kannada_amounts_keep_their_tens(text, spoken):
    assert sarvam.kannada_sums(text) == spoken
