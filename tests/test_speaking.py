"""To stop a recording is to send it. Nobody has to find a button after that."""
from types import SimpleNamespace as NS

import streamlit as st

from core import sarvam
from tests.test_app import app, press, show  # noqa: F401
from ui import common


def sound(data: bytes):
    return NS(getvalue=lambda: data)


def test_each_recording_is_sent_once(monkeypatch):
    monkeypatch.setattr(common.st, "session_state", {})
    assert not common.just_spoken(None, "talk")
    assert common.just_spoken(sound(b"one"), "talk")
    assert not common.just_spoken(sound(b"one"), "talk")
    assert common.just_spoken(sound(b"two"), "talk")
    assert common.just_spoken(sound(b"two"), "wealth")         # each microphone counts for itself


def test_talk_reads_a_recording_without_a_tap(app, monkeypatch):  # noqa: F811
    calls = []
    show(app, "Log")
    row = {"amount": 80.0, "category": "Transport", "merchant": "", "note": "", "fee": None,
           "kind": "expense", "spent_on": "2026-01-01"}
    monkeypatch.setattr(sarvam, "transcribe", lambda data: calls.append("hear") or "auto 80")
    monkeypatch.setattr(sarvam, "parse_expenses", lambda *a, **k: calls.append("read")
                        or sarvam.ParseResult([row], "ok"))
    monkeypatch.setattr(st, "audio_input", lambda *a, **k: sound(b"voice"))
    app.run()
    assert not app.exception and calls == ["hear", "read"]
    assert [d["amount"] for d in app.session_state["drafts"]] == [80.0]
    press(app, "Cancel")
    assert calls == ["hear", "read"]                           # the same sound is not sent again


def test_a_silent_recording_asks_again_and_does_not_repeat(app, monkeypatch):  # noqa: F811
    calls = []
    show(app, "Log")
    monkeypatch.setattr(sarvam, "transcribe", lambda data: calls.append("hear") or "")
    monkeypatch.setattr(st, "audio_input", lambda *a, **k: sound(b"hush"))
    app.run()
    assert calls == ["hear"] and any("I heard no words" in w.value for w in app.warning)
    app.run()
    assert calls == ["hear"] and "drafts" not in app.session_state
