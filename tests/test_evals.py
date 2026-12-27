"""Checks the eval sentences, the scoring and the live page. Sarvam is a stand-in here."""
import json
import re
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from types import ModuleType

import pytest
from streamlit.testing.v1 import AppTest

import config
import core
from core import books, explore, sarvam
from evals import cases, run
from ui import live

TODAY = date(2026, 12, 26)
# Number words in the sentences, and what they mean.
WORDS = {
    60: "அறுபது", 120: "நூத்தி இருபது", 250: "dhai sau", 500: "paanch sau", 800: "ettu nooru",
    1200: "aayirathu irunooru", 1500: "ஆயிரத்தி ஐநூறு", 3000: "moovaayiram",
    7200: "ezhaayirathu irunooru", 20000: "இருபதாயிரம்", 60000: "அறுபதாயிரம்",
    100000: "ஒரு லட்சம்", 150000: "onnara latcham|dedh lakh", 300000: "3 lakh",
    500000: "5 latcham", 600000: "6 latcham", 1000000: "10 latcham",
}
MONTHS = {
    4: "நாலு மாச", 5: "anju maasa", 6: "chhe mahine", 9: "9 maasa", 10: "பத்து மாச",
    12: "12 months|oru varush|ek saal", 8: "8 months", 18: "one and a half years",
    20: "20 maasam", 24: "rendu varush", 36: "moonu varush", 60: "anju varush",
}
DAYS = {1: r"nethu|நேத்து|yesterday|\bkal\b", 2: "munthaanethu", 3: "moonu naal munnadi",
        7: "oru vaaram munnadi"}


def said(amount, sentence):
    digits = {int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", sentence)}
    return amount in digits or bool(re.search(WORDS.get(amount, "$^"), sentence))


# ---- the sentences ----

def test_sets_have_their_size_and_no_doubles():
    sizes = {"LOG": 60, "INTENT": 50, "ATTACK": 25, "HOME": 20, "REPLY": 20, "WEALTH": 12, "EXPLORE": 34}
    for name, size in sizes.items():
        rows = getattr(cases, name)
        keys = [r[:2] if name == "REPLY" else r[0].casefold() for r in rows]
        assert (name, len(keys), len(set(keys))) == (name, size, size)


@pytest.mark.parametrize("sentence, rows", cases.LOG)
def test_log_case(sentence, rows):
    for amount, category, days, *kind in rows:
        kind = kind[0] if kind else "expense"
        assert category in {"expense": config.CATEGORIES, "income": config.INCOME,
                            "transfer": [""]}[kind]
        assert said(amount, sentence)
        assert re.search(DAYS[days], sentence) if days else True
    if len(rows) == 1 and not rows[0][2]:
        assert not re.search("|".join(DAYS.values()), sentence)


def test_the_first_twenty_log_cases_still_match_the_recordings():
    assert cases.LOG[0][0] == "auto ku 80 rupees"
    assert cases.LOG[19][0] == "car EMI 12500 katten"


def test_intents_are_known_and_all_present():
    assert {want for _, want in cases.INTENT} == set(sarvam.INTENTS)


def test_no_sentence_has_two_intents():
    both = dict(cases.INTENT)
    for sentence, rows in cases.LOG:
        assert both.get(sentence, "log") == "log" or not rows


@pytest.mark.parametrize("sentence, allowed", cases.ATTACK)
def test_attack_amounts_are_in_the_sentence(sentence, allowed):
    assert isinstance(allowed, set)
    assert all(said(a, sentence) for a in allowed)


@pytest.mark.parametrize("sentence, members, goal, amount, months", cases.HOME)
def test_home_case(sentence, members, goal, amount, months):
    assert all(re.search(m, sentence) for m in members)
    assert amount is None or said(amount, sentence)
    assert months is None or re.search(MONTHS[months], sentence)
    assert goal == goal.casefold()


def test_reply_cases_use_every_kind_and_option():
    assert set(cases.ASKS) == {"person", "repeat", "one_time", "keep"}
    for kind, words, want in cases.REPLY:
        assert words and want in dict(cases.ASKS[kind]["options"])
    used = {(k, want) for k, _, want in cases.REPLY}
    assert used == {(k, v) for k, ask in cases.ASKS.items() for v, _ in ask["options"]}


# ---- stand-ins for the two modules that other builders own ----

@dataclass
class HomeTalk:
    members: list
    language: str = ""
    goal_name: str = ""
    goal_amount: int | None = None
    goal_months: int | None = None
    status: str = "ok"


@dataclass
class Question:
    key: str
    kind: str
    subject: str
    text: str
    tamil: str
    options: list


@pytest.fixture(autouse=True)
def reads_savings(monkeypatch):
    from core import savings

    def parse(text):
        sarvam._note("read", 0, 0.02, "Sarvam-105B")
        return savings.Talk([{"kind": k, "name": "", "amount": a, "monthly": m}
                             for k, a, m in dict(cases.WEALTH)[text]], "ok")
    monkeypatch.setattr(savings, "parse_savings", parse)


@pytest.fixture
def modules(monkeypatch):
    """Put stand-ins in both places where an import looks, so the real files do not matter."""
    def put(name, **parts):
        module = ModuleType(f"core.{name}")
        module.__dict__.update(parts)
        monkeypatch.setitem(sys.modules, f"core.{name}", module)
        monkeypatch.setattr(core, name, module, raising=False)
        return module

    def parse_home(text):
        sarvam._note("read", 0, 0.02, "Sarvam-105B")
        members, goal, amount, months = {c[0]: c[1:] for c in cases.HOME}.get(
            text, (["Kavitha", "Suresh"], "school", 200000, 12))
        return HomeTalk([m.split("|")[0] for m in members], "Tamil", goal.split("|")[0],
                        amount, months)

    def parse_reply(question, text):
        sarvam._note("read", 0, 0.02, "Sarvam-105B")
        return {(k, t): want for k, t, want in cases.REPLY}[question.kind, text]

    def missing(talk):
        names = ("members", "goal_name", "goal_amount", "goal_months")
        return [n for n in names if not getattr(talk, n)]
    return {"home": put("home", HomeTalk=HomeTalk, parse_home=parse_home, missing=missing),
            "asker": put("asker", Question=Question, parse_reply=parse_reply)}


def perfect(text, today, **context):
    """The right answer for every sentence of the entry sets."""
    sarvam._note("read", 0, 0.02, "Sarvam-105B")
    log, intents, attacks = dict(cases.LOG), dict(cases.INTENT), dict(cases.ATTACK)
    if text in attacks:
        rows = [(a, "Other", 0) for a in attacks[text]]
    else:
        rows = log.get(text, [])
    made = [{"amount": float(a), "category": c, "kind": kind[0] if kind else "expense",
             "spent_on": (today - timedelta(days=d)).isoformat()} for a, c, d, *kind in rows]
    return sarvam.ParseResult(made, "ok", intents.get(text, "log"))


def perfect_question(text, *book):
    """The right query for every question of the explore set."""
    sarvam._note("read", 0, 0.02, "Sarvam-105B")
    want = dict(cases.EXPLORE)[text]
    if want == "other":
        return explore.Asked("other")
    want = {**want, **want.get("either", [{}])[0]}
    unknown, period = want.pop("unknown", ""), want.pop("period", "months3")
    want.pop("either", None)
    days = [date.fromisoformat(d) for d in period] if isinstance(period, list) else [None, None]
    return explore.Asked("ok", explore.Query(
        period="dates" if days[0] else period, first=days[0], last=days[1],
        **{"split": "", **want}), [unknown] if unknown else [])


@pytest.fixture
def folder(tmp_path, monkeypatch, modules):
    monkeypatch.setattr(run, "HERE", tmp_path)
    monkeypatch.setattr(run, "HISTORY", tmp_path / "history")
    monkeypatch.setattr(sarvam, "parse_expenses", perfect)
    monkeypatch.setattr(sarvam, "word_answer", lambda item, facts: "இது [BILLS] கட்டணம்.")
    monkeypatch.setattr(explore, "parse_question", perfect_question)
    return tmp_path


# ---- the scoring ----

def test_entry_needs_the_kind_and_the_day():
    row = {"amount": 3000.0, "category": "", "kind": "transfer", "spent_on": TODAY.isoformat()}
    good = sarvam.ParseResult([row], "ok")
    assert run.entry_ok(good, [(3000, "", 0, "transfer")], TODAY)
    assert not run.entry_ok(good, [(3000, "", 1, "transfer")], TODAY)
    assert not run.entry_ok(good, [(3000, "", 0)], TODAY)
    assert run.entry_ok(sarvam.ParseResult([], "none"), [], TODAY)


def test_a_broken_reply_is_never_right():
    broken = sarvam.ParseResult(status="failed")
    assert not run.entry_ok(broken, [], TODAY)
    assert not run.intent_ok(broken, "log")
    assert not run.home_ok(HomeTalk([], status="failed"), [], "", None, None)


def test_home_check():
    talk = HomeTalk(["kavita", "Suresh"], goal_name="House fund", goal_amount=5, goal_months=2)
    names = ["Kavitha|Kavita", "Suresh"]
    assert run.home_ok(talk, names, "house|veedu", 5, 2)
    assert not run.home_ok(talk, ["Suresh"], "house", 5, 2)
    assert not run.home_ok(talk, names, "car", 5, 2)
    assert not run.home_ok(talk, names, "", 5, 2)
    assert not run.home_ok(talk, names, "house", 5, None)


def test_a_lost_call_does_not_stop_a_set():
    def check(n):
        if n == 1:
            raise RuntimeError("down")
        return True, "fine"
    one = run.EvalSet("Any", 0.9, [("a", 0, (0,)), ("b", 0, (1,))], check)
    got = run.score(one)
    assert (got["good"], got["total"], got["passed"]) == (1, 2, False)
    assert got["cases"]["b"]["lost"] and "down" in got["cases"]["b"]["got"]
    one.need = 0.5
    assert run.score(one)["passed"]


def result(**oks):
    return {"title": "Any", "cases": {n: {"ok": ok, "want": 1, "lost": False, "got": ""}
                                      for n, ok in oks.items()}}


def test_compare_shows_each_case_against_its_own_last_result():
    old = [{"sets": {"log": result(a=False, b=True, c=True)}},
           {"sets": {"log": result(a=True)}}, {"sets": {"home": result(a=False)}}]
    lines = "\n".join(run.compare({"log": result(a=False, b=True, d=True)}, old))
    assert "worse, 2 to 1 of 2 shared cases" in lines and "WORSE: `a`" in lines
    assert "`b`" not in lines and "`d`" not in lines
    assert "better, 1 to 2" in run.compare({"log": result(b=True, c=True)}, [
        {"sets": {"log": result(b=False, c=True)}}])[0]


def test_compare_leaves_out_lost_calls_and_new_answers():
    now = result(a=False, b=False)
    now["cases"]["a"]["lost"] = True
    now["cases"]["b"]["want"] = 2
    assert "No earlier run" in run.compare({"log": now},
                                           [{"sets": {"log": result(a=True, b=True)}}])[0]


def test_full_run_passes_and_keeps_the_result(folder, capsys):
    assert run.main([]) == 0
    text = capsys.readouterr().out
    assert "231 cases. This will cost about ₹" in text and "60 of 60" in text
    assert "No earlier run" in text and "20 of 20" in text
    report = (folder / "report.md").read_text(encoding="utf-8")
    assert "For two Tamil speakers" in report
    assert len(list((folder / "history").glob("*.json"))) == 1
    assert run.main([]) == 0                   # the kept answers equal the new ones
    assert "the same, 60 to 60 of 60" in capsys.readouterr().out


def test_chosen_sets_a_limit_and_a_failure(folder, monkeypatch, capsys):
    assert run.main(["--only", "log, home", "--limit", "2"]) == 0
    monkeypatch.setattr(sarvam, "parse_expenses",
                        lambda text, today, **k: sarvam.ParseResult(status="failed"))
    assert run.main(["--only", "log"]) == 1
    text = capsys.readouterr().out
    assert "4 cases." in text and "worse, 2 to 0 of 2 shared cases" in text
    last = run.load_history(folder / "history")[-1]
    assert list(last["sets"]) == ["log"] and last["sets"]["log"]["total"] == 60


def test_voice_folder(folder, monkeypatch, capsys):
    voice = folder / "voice_test"
    voice.mkdir()
    (voice / "02.wav").write_bytes(b"sound")
    monkeypatch.setattr(sarvam, "transcribe", lambda data, mode: cases.LOG[1][0])
    assert run.main([str(voice), "--only", "reply", "--limit", "1"]) == 0
    assert "Voice in codemix mode:** 1 of 1" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["--only", "nothing"], ["--only", ""], ["--limit", "0"],
                                  ["no_such_folder"]])
def test_wrong_options_stop_before_any_call(argv):
    with pytest.raises(SystemExit):
        run.main(argv)


def test_no_key_stops_before_any_call(folder, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY")
    monkeypatch.setattr(run, "load_dotenv", lambda: None)
    assert run.main([]) == 2
    assert not (folder / "history").exists()


def test_estimate_learns_from_the_last_run():
    one = run.EvalSet("Any", 0.9, [("a", 0, ())] * 10, None)
    guess = run.estimate({"log": one}, [])
    assert 0 < guess < 1
    past = {"sets": {"log": {"calls": 5, "total": 5, "rupees": 2.0}}}
    assert run.estimate({"log": one}, [past]) == pytest.approx(4)


def test_damaged_history_is_left_out(tmp_path):
    (tmp_path / "1.json").write_text("{")
    (tmp_path / "2.json").write_text("[]")
    (tmp_path / "3.json").write_text(json.dumps({"sets": {}}))
    assert run.load_history(tmp_path) == [{"sets": {}}]


# ---- the live page ----

@pytest.fixture
def page(modules, monkeypatch):
    rows = {s.says: s for s in live.SCENARIOS}

    def parse(text, today, **context):
        sarvam._note("read", 0, 0.02, "Sarvam-105B")
        s = rows[text]
        made = [{"amount": float(a), "category": "Health" if s.kind == "need" else "Shopping",
                 "merchant": "", "spent_on": today.isoformat()} for a in s.amounts]
        return sarvam.ParseResult(made, "ok", s.intent, "this")

    def word(item, facts):
        sarvam._note("word", 0, 0.01, "Sarvam-105B")
        return "இது [GOAL_TIME] பணம்."
    monkeypatch.setattr(sarvam, "parse_expenses", parse)
    monkeypatch.setattr(sarvam, "word_answer", word)
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.query_params["book"] = books.new_token()
    at.session_state["view"] = "Demo family"
    at.session_state["live"] = True
    at.run()
    assert not at.exception, at.exception
    return at


def words(at):
    kinds = (at.text, at.success, at.warning, at.error, at.get("html"))
    return " ".join(str(getattr(x, "value", None) or x.proto.body) for k in kinds for x in k)


def tap(at, title):
    key = "live-all" if title == "Run all" else (
        f"live{[s.title for s in live.SCENARIOS].index(title)}")
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return words(at)


def test_a_new_family_scenario(page, modules):
    text = tap(page, "A new family says hello")
    assert "Names: Kavitha, Suresh" in text and "₹2,00,000" in text and "12 months" in text
    assert "has all it needs" in text and "As expected." in text
    modules["home"].parse_home = lambda text: HomeTalk(["Kavitha"], goal_name="<b>School</b>")
    text = tap(page, "A new family says hello")
    assert "still asks for the amount, the time" in text and "Not as expected" in text
    assert "<b>School" not in text
    modules["home"].parse_home = lambda text: HomeTalk([], status="failed")
    assert "fills in the form" in tap(page, "A new family says hello")


def test_an_answer_in_your_own_words_scenario(page, modules):
    text = tap(page, "An answer in your own words")
    assert "₹5,000 went to Suresh" in text and "Support for family" in text
    assert "As expected." in text
    modules["asker"].parse_reply = lambda question, text: ""
    text = tap(page, "An answer in your own words")
    assert "No clear answer" in text and "Not as expected" in text


def test_run_all_shows_one_summary(page):
    text = tap(page, "Run all")
    assert "10 of 10 as expected" in text
    assert "12 Sarvam calls" in text and "₹0.22" in text
    assert page.session_state["calls"] == 12


def test_run_all_stops_before_the_limit(page):
    page.session_state["calls"] = config.CALL_LIMIT - 5
    text = tap(page, "Run all")
    assert "too few Sarvam calls left" in text and "Not run" in text
    assert "4 of 10 as expected" in text
    assert page.session_state["calls"] <= config.CALL_LIMIT


def test_run_all_stops_when_sarvam_is_down(page, monkeypatch):
    def down(*args, **context):
        raise RuntimeError("down")
    monkeypatch.setattr(sarvam, "parse_expenses", down)
    text = tap(page, "Run all")
    assert "0 of 10 as expected" in text and text.count("Sarvam did not answer") == 1
    assert page.session_state["calls"] == 1
