"""A shop that the family named must not be lost, because a leak is found by its name."""
import json
from datetime import date
from types import SimpleNamespace as NS

import pytest

from core import review, sarvam

TODAY = date(2026, 12, 27)


def read(monkeypatch, sentence, *rows, intent="log"):
    """What the app keeps when the model answers with these (amount, category, merchant)."""
    reply = json.dumps({"intent": intent, "item": "", "expenses": [
        {"kind": "expense", "amount": a, "category": c, "merchant": m,
         "spent_on": TODAY.isoformat()} for a, c, m in rows]})
    monkeypatch.setattr(sarvam, "_chat", lambda *a: (reply, "stop"))
    return [r["merchant"] for r in sarvam.parse_expenses(sentence, TODAY).rows]


def test_a_lost_name_comes_back_from_the_sentence(monkeypatch):
    got = read(monkeypatch, "auto ku 80, Swiggy la 450",
               (80, "Transport", ""), (450, "Restaurants", ""))
    assert got == ["", "Swiggy"]
    assert review.group_of("Restaurants", got[1]) == "Food delivery"


@pytest.mark.parametrize("sentence, row, name", [
    ("I spent 80 rupees on auto and 450 rupees on swiggy.", (450, "Restaurants", ""), "Swiggy"),
    ("swiggy instamart 1,250. auto 80", (1250, "Groceries", ""), "Swiggy Instamart"),
    ("ஸ்விக்கில 450, ஆட்டோ 80", (450, "Restaurants", ""), "ஸ்விக்கி"),
    ("Uber ku Rs.210", (210, "Transport", ""), "Uber"),
    ("Swiggy la naanooru rubaa", (400, "Restaurants", ""), "Swiggy"),       # one clause, one entry
])
def test_a_clear_name_is_used(monkeypatch, sentence, row, name):
    assert read(monkeypatch, sentence, row) == [name]


@pytest.mark.parametrize("sentence, rows", [
    ("Swiggy order cancel, hotel la 450", [(450, "Restaurants", "")]),
    ("Swiggy illa hotel la 450", [(450, "Restaurants", "")]),
    ("Swiggy 450, hotel 450", [(450, "Restaurants", ""), (450, "Restaurants", "")]),
    ("Swiggy Zomato 450", [(450, "Restaurants", "")]),
    ("Swiggy ku auto 80", [(80, "Transport", "")]),
    ("paal 60 Swiggy 450", [(60, "Groceries", ""), (450, "Restaurants", "")]),
    ("Ola scooter EMI 3000", [(3000, "EMI", "")]),
    ("hotel 450", [(450, "Restaurants", "")]),
])
def test_an_unclear_name_is_left_out(monkeypatch, sentence, rows):
    assert not any(read(monkeypatch, sentence, *rows))


def test_the_name_from_the_model_stays(monkeypatch):
    assert read(monkeypatch, "Swiggy la 450", (450, "Restaurants", "Swiggy Genie")) == [
        "Swiggy Genie"]


# ---- the words of a photo ----

@pytest.mark.parametrize("status, text", [("completed", "Total 312\nThank you"), ("failed", "")])
def test_photo_text(monkeypatch, status, text):
    page = NS(blocks=[NS(text="Total 312"), NS(text="Thank you")])
    api = NS(parse=lambda **k: NS(job_id="1"), get_status=lambda i: NS(status=status),
             get_results=lambda i: NS(documents=[NS(pages=[page])]))
    monkeypatch.setattr(sarvam, "client", lambda: NS(doc_ai=api))
    lines = []
    mark = sarvam.METER.set(lines)
    assert sarvam.photo_text(b"x", "image/jpeg") == text
    sarvam.METER.reset(mark)
    assert [x["call"] for x in lines] == (["bill"] if text else [])


def test_photo_text_gives_up_after_the_wait(monkeypatch):
    api = NS(parse=lambda **k: NS(job_id="1"), get_status=lambda i: NS(status="running"))
    monkeypatch.setattr(sarvam, "client", lambda: NS(doc_ai=api))
    assert sarvam.photo_text(b"x", "image/png", wait=-1) == ""
    assert sarvam.read_bill(b"x", "image/png", TODAY, wait=-1).status == "failed"
