"""One test for each fault that the review of phase 2 found."""
import io
import json
import os
import runpy
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from core import asker, db, sarvam, store
from core import facts as told
from evals import run
from tests.test_app import app, book_path, field, press, show, words  # noqa: F401
from tests.test_asker import TODAY, ago, app_today, ask, pay

ROOT = Path(__file__).parent.parent


# ---- money ----

def test_a_refund_never_becomes_the_monthly_entry(book):
    q = ask(book, [pay(ago(38), 1500, "Cult", "Entertainment"),
                   pay(ago(8), 1500, "Cult", "Entertainment"),
                   pay(ago(2), 300, "Cult", "Refund", kind="income")])
    entry = asker.monthly_entry(q.subject, db.load_entries(book), TODAY)["entry"]
    assert (entry["kind"], entry["amount"]) == ("expense", 1500)


def test_one_fact_hides_one_of_two_equal_expenses(book):
    db.add([pay(ago(6), 6000, "Croma", "Shopping")] * 2, "text", "Asha", book)
    df = db.load(book)
    db.save_fact("one_time", told.payment_name(next(df.itertuples())), "once", TODAY, book)
    assert len(told.once(db.facts(book), df)) == 1


def test_the_monthly_entry_is_saved_before_the_question_closes(app, monkeypatch):  # noqa: F811
    """A second tap can stop the script, and a closed question never comes back."""
    path, order, today = book_path(app), [], app_today(app)
    db.add([pay(today - timedelta(days=d), 1500, "Gym", "Education") for d in (31, 1)],
           "text", "Me", path)
    show(app, "Review")
    for name in ("save_recurring", "close_question"):
        real = getattr(db, name)
        monkeypatch.setattr(db, name, lambda *a, _r=real, _n=name: (order.append(_n), _r(*a)))
    press(app, "Yes, every month")
    assert order == ["save_recurring", "close_question"]


def test_a_new_goal_without_an_amount_is_not_dropped_silently(app):  # noqa: F811
    show(app, "More")
    field(app.text_input, "What is your one goal?").set_value("Bike")
    press(app, "Save")
    assert app.error and store.load_profile(book_path(app)) is None


# ---- one question a day ----

def test_an_answer_to_an_old_question_brings_no_second_one(app):  # noqa: F811
    path, today = book_path(app), app_today(app)
    db.add([pay(today - timedelta(days=5), 2500, "Ravi"),
            pay(today - timedelta(days=4), 2500, "Kumar")], "text", "Me", path)
    db.add_question("person:ravi", today - timedelta(days=1), path)
    show(app, "Review")
    press(app, "Rent")
    assert [q["key"] for q in db.questions(path)] == ["person:ravi"]
    assert "Skip" not in [b.label for b in app.button]


def test_a_closed_question_keeps_its_day(book):
    db.add_question("person:ravi", ago(3), book)
    db.close_question("person:ravi", "skipped", "", book)
    db.add_question("person:ravi", TODAY, book)
    assert db.questions(book)[0]["asked_on"] == ago(3).isoformat()


# ---- privacy ----

@pytest.mark.parametrize("name", [
    "Apollo Hospitals", "City Clinics", "Smile Dentist", "Sai Nursing Home", "MedPlus",
    "Physiotherapy", "Fertility centre", "Marundhu kadai", "Marunthu", "Aspathiri",
    "Mind counselling", "Doctors"])
def test_care_gets_no_question(book, name):
    assert ask(book, [pay(ago(3), 5000, name)]) is None


@pytest.mark.parametrize("label, value", [
    ("Who adds expenses? (put a comma between names)", "Asha 98765 43210"),
    ("What is your one goal?", "Loan 123456789")])
def test_the_setup_form_keeps_no_long_number(app, label, value):  # noqa: F811
    show(app, "More")
    field(app.text_input, label).set_value(value)
    field(app.number_input, "Amount you need (₹)").set_value(5000)
    press(app, "Save")
    assert app.error and store.load_profile(book_path(app)) is None


def test_names_and_goals_are_text_and_not_markdown(app):  # noqa: F811
    store.save_profile({"members": ["*Asha*", ":red[Rahul]"], "moment": "![x](http://x.in)",
                        "goal": {"name": "![x](http://x.in)", "target": 5000, "saved": 0,
                                 "months": 5}}, book_path(app))
    show(app, "Log")
    who = next(g for g in app.get("button_group") if g.key.startswith("who"))
    assert who.options[0] == r"\*Asha\*"
    for page in ("Goal", "More"):
        show(app, page)             # st.html escapes the name and never reads Markdown
        drawn = [*app.markdown, *app.subheader, *app.caption, *app.title]
        assert drawn and not any("![x](" in x.value for x in drawn)
        assert "<img src=" not in words(app)


# ---- the first talk ----

def test_typed_words_are_used_if_hearing_fails(monkeypatch):
    from ui import welcome
    seen, state = [], {"calls": 0}
    monkeypatch.setattr(welcome, "state", state)
    monkeypatch.setattr(welcome.st, "rerun", lambda: None)
    monkeypatch.setattr(welcome, "sarvam_call", lambda work, x, book: (
        None if work is sarvam.transcribe else seen.append(x)))
    welcome.listen(type("B", (), {"path": "x"}), b"sound", "We are Asha and Rahul")
    assert seen == ["We are Asha and Rahul"]
    assert list(state)[-1] == "welcome-talk-x"       # the page needs the other two first


# ---- the page itself ----

def test_the_next_run_moves_nothing(app):  # noqa: F811
    """The scroll script is there for one run only. If the parts below it move up, the browser
    draws them again, and an open box closes with its message inside."""
    show(app, "Entries")
    first = [type(x).__name__ for x in show(app, "Log").main.children.values()]
    assert [type(x).__name__ for x in app.run().main.children.values()] == first


# ---- the scripts of the team, on Windows ----

def test_evals_print_tamil_on_an_old_console(tmp_path, monkeypatch):
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(run, "HERE", tmp_path)
    monkeypatch.setattr(run, "HISTORY", tmp_path / "history")
    monkeypatch.setattr(run, "build_sets", lambda *a: {"log": run.EvalSet(
        "Log", 1.0, [("ஆட்டோ", 1, ())], lambda: (False, "ஆட்டோ ₹80"))})
    assert run.main([]) == 1
    out.flush()
    assert "ஆட்டோ" in out.buffer.getvalue().decode("utf-8")


@pytest.mark.parametrize("script", ["check_setup.py", "make_demo_audio.py"])
def test_scripts_print_tamil_on_an_old_console(script, monkeypatch, tmp_path):
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sarvam, "speak", lambda text: b"mp3")
    monkeypatch.setattr(sarvam, "parse_expenses", lambda *a: sarvam.ParseResult(
        [{"merchant": "ஆட்டோ"}], "ok"))
    monkeypatch.setattr(Path, "write_bytes", lambda *a: 3)
    monkeypatch.setattr(Path, "mkdir", lambda *a, **k: None)
    runpy.run_path(str(ROOT / script), run_name="__main__")
    out.flush()
    assert "ஆட்டோ" in out.buffer.getvalue().decode("utf-8") or script != "check_setup.py"


@pytest.mark.parametrize("script", ["check_setup.py", "make_demo_audio.py"])
def test_scripts_say_that_the_key_is_missing(script):
    done = subprocess.run([sys.executable, str(ROOT / script)], capture_output=True, text=True,
                          env={**os.environ, "SARVAM_API_KEY": ""})
    assert done.returncode == 1 and ".env" in done.stderr and "Traceback" not in done.stderr


@pytest.mark.parametrize("sets", [
    {"log": None}, {"log": {}}, {"log": {"calls": 1, "total": 1, "rupees": 1, "cases": []}},
    {"log": {"calls": 1, "total": 1, "rupees": 1, "cases": {"a": {"ok": True}}}}])
def test_history_with_missing_parts_is_left_out(tmp_path, sets):
    (tmp_path / "a.json").write_text(json.dumps({"sets": sets}), encoding="utf-8")
    assert run.load_history(tmp_path) == []


def test_a_sarvam_error_with_tamil_does_not_break_the_page(monkeypatch):
    from ui import common
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)

    def fail():
        raise ValueError("ஆட்டோ")
    assert common.sarvam_call(fail) is None
