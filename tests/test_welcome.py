"""The landing page: reading the reply, then the real screens with a stand-in for Sarvam."""
import json
from datetime import date
from types import SimpleNamespace as NS

import pytest
from streamlit.testing.v1 import AppTest

import config
from core import books, db, home, sarvam, store
from tests.test_app import field, press, show, words

FULL = {"members": ["Asha", "Rahul"], "language": "Tamil", "goal_name": "School fund",
        "goal_amount": 60000, "goal_time": 2, "time_unit": "years"}
EMPTY = {"members": [], "language": "", "goal_name": "", "goal_amount": 0, "goal_time": 0,
         "time_unit": ""}
SAID = "We are Asha and Rahul. We want a school fund of 60000 in 2 years."


def clean(**changes):
    return home.clean_home(json.dumps({**EMPTY, **changes}))


# ---- reading the reply ----

def test_full_reply():
    talk = clean(**FULL)
    assert talk == home.HomeTalk(["Asha", "Rahul"], "Tamil", "School fund", 60000, 24, "ok")
    assert home.missing(talk) == []


@pytest.mark.parametrize("raw", ["", "sorry", '{"members": ["As', "[]", "{}", '{"x": 1}',
                                 "{" * 5000 + "}"])
def test_broken_reply_fails(raw):
    talk = home.clean_home(raw)
    assert talk.status == "failed" and home.missing(talk) == list(home.PARTS)


def test_wrong_types_become_missing():
    talk = clean(members="Asha", language="French", goal_name=["x"], goal_amount="lots",
                 goal_time=True, time_unit=[])
    assert talk == home.HomeTalk(status="ok")


@pytest.mark.parametrize("amount, kept", [
    (1, 1), (9_999_999, 9_999_999), (150000.0, 150000), ("1,50,000", 150000), (0, None),
    (-5, None), (10_000_000, None), (None, None), (True, None), (float("nan"), None),
    (float("inf"), None), (10 ** 400, None)])
def test_amount_limits(amount, kept):
    assert clean(goal_amount=amount).goal_amount == kept


@pytest.mark.parametrize("time, unit, kept", [
    (2, "years", 24), (1.5, "years", 18), (6, "months", 6), (10, "years", 120), (11, "years", None),
    (121, "months", None), (2, "", None), (0, "years", None), (-1, "months", None)])
def test_python_turns_years_into_months(time, unit, kept):
    assert clean(goal_time=time, time_unit=unit).goal_months == kept


def test_names_are_cleaned():
    got = clean(members=["  Asha ", "asha", "me", "My wife", "Rahul 2", "", 7, "x" * 40, "மீனா",
                         "A", "B", "C", "D"]).members
    assert got == ["Asha", "x" * 30, "மீனா", "A", "B", "C"]
    assert home.split_names("Asha, Anand & Rahul and Meena") == ["Asha", "Anand", "Rahul", "Meena"]
    assert home.names_problem("Asha, 98400") and home.names_problem("a,b,c,d,e,f,g")
    assert home.names_problem("Asha, " + "x" * 31) and home.names_problem("Asha, ?")
    assert home.names_problem("Asha, Rahul") == home.names_problem("") == ""


def test_goal_name_never_keeps_a_long_number():
    assert clean(goal_name="  School   fund ").goal_name == "School fund"
    assert clean(goal_name="Loan 1234 5678 9012").goal_name == ""
    assert clean(goal_name="50000").goal_name == ""


@pytest.mark.parametrize("text, names, amount, months", [
    (SAID, ["Asha", "Rahul"], 60000, 24),
    ("Naanga Asha, Rahul. School fund, onnara latcham, rendu varushathula",
     ["Asha", "Rahul"], 60000, 24),
    ("நாங்க ஆஷா, ராகுல். ஒரு லட்சம், இரண்டு வருஷம்", ["Asha", "Rahul"], 60000, 24),
    ("We want a school fund", [], None, None),          # the model made up the rest
    ("Asha here. School fund in 2 years", ["Asha"], None, 24),
    ("Asha. School fund of 60000", ["Asha"], 60000, None)])
def test_a_guess_of_the_model_is_dropped(monkeypatch, text, names, amount, months):
    calls = []

    def chat(messages, shape, name, max_tokens, call):
        calls.append((call, max_tokens))
        return json.dumps(FULL), "stop"
    monkeypatch.setattr(sarvam, "_chat", chat)
    talk = home.parse_home(text)
    assert (talk.members, talk.goal_amount, talk.goal_months) == (names, amount, months)
    assert calls == [("read", 2000)]


def test_cut_reply_fails(monkeypatch):
    monkeypatch.setattr(sarvam, "_chat", lambda *a: (json.dumps(FULL), "length"))
    assert home.parse_home(SAID).status == "failed"


def test_missing_order_and_half_goal():
    talk = home.HomeTalk(goal_amount=5)
    assert home.missing(talk) == ["members", "goal_name", "goal_months"]
    assert home.goal(talk) is None


# ---- the screens ----

@pytest.fixture
def fresh():
    """The very first screen."""
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.query_params["book"] = books.new_token()
    return ran(at)


@pytest.fixture
def new(fresh):
    """The talk, after the first screen."""
    return press(fresh, "Start our book")


def visit_again(at):
    """The same book link in a new visit."""
    again = AppTest.from_file("../app.py", default_timeout=30)
    again.query_params["book"] = at.session_state["open_path"][-29:-7]      # the token
    ran(again)
    assert path(again) == path(at)
    return again


def ran(at):
    at.run()
    assert not at.exception, at.exception
    return at


def path(at):
    return at.session_state["open_path"]


def landing(at):
    return "Tell me about your home" in words(at)


def choices(at):
    return "Start our book" in [b.label for b in at.button]


def tell(at, monkeypatch, **reply):
    monkeypatch.setattr(sarvam, "_chat", lambda *a: (json.dumps({**EMPTY, **reply}), "stop"))
    field(at.text_input, "Or type it").set_value(SAID)
    return press(at, "Tell Khazanchi")


def test_typed_talk_to_saved_profile(new, monkeypatch):
    assert landing(new) and "Sarvam receives your voice and your text" in words(new)
    assert not [b for b in new.get("button_group") if b.key == "page"]      # no tabs yet
    tell(new, monkeypatch, **FULL)
    assert "Is this right?" in words(new) and f"Heard: {SAID}" in words(new)
    assert "only key to your book" in words(new)
    assert store.load_profile(path(new)) is None
    press(new, "This is us")
    assert store.load_profile(path(new)) == {
        "space": "Asha and Rahul", "members": ["Asha", "Rahul"], "cut": 15,
        "moment": "After dinner", "language": "Tamil",
        "goal": {"name": "School fund", "target": 60000, "saved": 0, "months": 24}}
    assert new.session_state["page"] == "Log" and "keeps count" in words(new)
    assert "Asha and Rahul" in new.toast[0].value
    for what in ("talk", "heard", "skipped"):
        assert f"welcome-{what}-{path(new)}" not in new.session_state
    for page in ("Goal", "More", "Entries", "Review"):
        show(new, page)


def test_voice_is_heard_once(new, monkeypatch):
    heard = []

    def transcribe(sound):
        heard.append(sound)
        return SAID if sound == b"talk" else ""
    monkeypatch.setattr(sarvam, "transcribe", transcribe)
    monkeypatch.setattr(sarvam, "_chat", lambda *a: (json.dumps(FULL), "stop"))
    sound = {"now": b"quiet"}
    monkeypatch.setattr("streamlit.audio_input",
                        lambda *a, **k: NS(getvalue=lambda: sound["now"]))
    press(new, "Tell Khazanchi")
    press(new, "Tell Khazanchi")
    assert "I heard no words" in words(new) and heard == [b"quiet"]
    sound["now"] = b"talk"
    press(new, "Tell Khazanchi")
    assert "Is this right?" in words(new) and heard == [b"quiet", b"talk"]


def test_asks_only_the_missing_parts_one_at_a_time(new, monkeypatch):
    tell(new, monkeypatch, members=["Asha"], goal_name="School fund")
    text = words(new)
    assert "Family: Asha" in text and "How much do you need?" in text
    assert "In how many months?" not in text
    press(new, "Next")
    assert "Fill this in, or tap Skip" in words(new)
    field(new.number_input, "Amount you need (₹)").set_value(60000)
    press(new, "Next")
    assert "Amount: ₹60,000" in words(new) and "In how many months?" in words(new)
    field(new.number_input, "Months").set_value(24)
    press(new, "Next")
    field(new.text_input, "Names, with a comma between them").set_value("Asha, Rahul 9").run()
    press(new, "This is us")
    assert store.load_profile(path(new)) is None and "without digits" in words(new)
    field(new.text_input, "Names, with a comma between them").set_value("Asha, Meena").run()
    press(new, "This is us")
    got = store.load_profile(path(new))
    assert got["members"] == ["Asha", "Meena"] and got["goal"]["months"] == 24


@pytest.mark.parametrize("fail", ["hear", "read", "broken"])
def test_failure_goes_to_the_questions(new, monkeypatch, fail):
    def down(*a, **k):
        raise RuntimeError("down")
    monkeypatch.setattr(sarvam, "_chat", down if fail == "read" else lambda *a: ("oops", "stop"))
    if fail == "hear":
        monkeypatch.setattr(sarvam, "transcribe", down)
        monkeypatch.setattr("streamlit.audio_input", lambda *a, **k: NS(getvalue=lambda: b"x"))
    else:
        field(new.text_input, "Or type it").set_value(SAID)
    press(new, "Tell Khazanchi")
    assert "I could not read that" in words(new) and "Who is in your home?" in words(new)
    field(new.text_input, "Names, with a comma between them").set_value("Asha and Rahul")
    press(new, "Next")
    press(new, "Skip")                                  # no goal, so no amount and no months
    assert "Is this right?" in words(new)
    press(new, "This is us")
    got = store.load_profile(path(new))
    assert got["members"] == ["Asha", "Rahul"] and "goal" not in got
    for page in ("Goal", "More", "Entries", "Review", "Log"):
        show(new, page)


def test_everything_can_be_skipped(new, monkeypatch):
    tell(new, monkeypatch)
    press(new, "Skip")
    press(new, "Skip")
    press(new, "This is us")
    got = store.load_profile(path(new))
    assert got["members"] == ["Me", "Partner"] and got["space"] == "Our home"


def test_start_again_clears_the_talk(new, monkeypatch):
    tell(new, monkeypatch, **FULL)
    press(new, "Start again")
    assert landing(new) and field(new.text_input, "Or type it").value == ""
    tell(new, monkeypatch, **{**FULL, "goal_name": "Trip"})
    assert field(new.text_input, "Goal").value == "Trip"


def test_names_are_only_text(new, monkeypatch):
    tell(new, monkeypatch, members=["We", "Asha"], goal_name="<b>School</b> *x*")
    assert "&lt;b&gt;School&lt;/b&gt;" in words(new)


def test_first_screen_has_two_ways_in(fresh):
    text = words(fresh)
    assert choices(fresh) and not landing(fresh) and "keeps count" in text
    assert not fresh.text_input and "Demo family" not in text
    assert [(b.label, b.proto.type) for b in fresh.button] == [
        ("Try it", "primary"), ("Start our book", "tertiary")]
    press(fresh, "Start our book")
    assert landing(fresh) and not choices(fresh)
    assert choices(visit_again(fresh))                  # not finished, so it is still a first visit


def test_first_screen_shows_one_worked_example(monkeypatch, fresh):
    def no_call(*a, **k):
        raise AssertionError("The example must not call Sarvam")
    monkeypatch.setattr(sarvam, "_chat", no_call)
    text = words(ran(fresh))
    for word in ("auto", "80", "Swiggy", "450"):
        assert f"<mark>{word}</mark>" in text
    for name, kind, amount in (("Auto", "Transport", "₹80"), ("Swiggy", "Restaurants", "₹450")):
        assert f"<strong>{name}</strong><b>{amount}</b><small>{kind}</small>" in text
        assert config.ICONS[kind] in text
    assert text.index("For example") < text.index("<mark>") < text.index("It notices extra spending")
    assert db.load(path(fresh)).empty                   # it is not the visitor's own data


def test_example_is_only_on_the_first_screen(fresh):
    press(fresh, "Start our book")
    assert "It notices extra spending" not in words(fresh)
    assert "Log an expense first" in [b.label for b in fresh.button]


def test_look_at_the_demo_and_come_back(fresh):
    press(fresh, "Try it")
    assert not choices(fresh) and fresh.session_state["page"] == "Log"
    press(fresh, "Leave the demo")
    assert choices(fresh)


def test_a_skip_is_remembered(fresh):
    press(fresh, "Start our book")
    press(fresh, "Log an expense first")
    assert "keeps count" in words(fresh) and "only key" in fresh.toast[0].value
    assert store.load_profile(path(fresh)) is None
    again = visit_again(fresh)
    assert not landing(again) and not choices(again)
    for page in ("Goal", "Deals", "Entries", "Review", "More"):
        show(again, page)
    field(again.text_input, "Name this book").set_value("Our nest")
    press(again, "Save")
    assert store.load_profile(path(again))["space"] == "Our nest"
    assert not choices(visit_again(again))


def test_a_skip_is_remembered_for_years(fresh):
    press(fresh, "Start our book")
    press(fresh, "Log an expense first")
    db._run(path(fresh), "UPDATE nudges SET fired_on = '2020-01-01'")
    assert not choices(visit_again(fresh))


def test_not_in_the_demo_or_in_a_used_book(new):
    new.session_state["view"] = "Demo family"
    assert not landing(ran(new))
    new.session_state["view"] = "My book"
    assert landing(ran(new))
    db.add([{"spent_on": date.today().isoformat(), "amount": 5, "category": "Other",
             "merchant": "", "note": ""}], "text", "Me", path(new))
    assert not landing(ran(new))


def test_local_book(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCAL_MODE", "1")
    monkeypatch.setattr(books, "LOCAL_PATH", str(tmp_path / "home.db"))
    at = ran(AppTest.from_file("../app.py", default_timeout=30))
    press(at, "Start our book")
    assert landing(at)
    tell(at, monkeypatch, **FULL)
    assert "only key" not in words(at)
    press(at, "This is us")
    assert store.load_profile(str(tmp_path / "home.db"))["members"] == ["Asha", "Rahul"]


def test_old_book_with_only_hidden_entries_is_a_used_book(new):
    db.add([{"spent_on": "2026-01-01", "amount": 5, "category": "Other", "merchant": "",
             "note": ""}], "text", "Me", path(new))
    db._run(path(new), "UPDATE expenses SET private = 1")
    assert not landing(ran(new))
