"""Sends our requests through the real Sarvam SDK to a stand-in server.

This proves the shape of the requests. Only evals/run.py proves the quality of the answers.
"""
import base64
import io
import json
import wave
from datetime import date

import httpx
import pytest
from sarvamai import SarvamAI

import config
from core import sarvam


def silence(seconds: int) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\0\0" * 16000 * seconds)
    return out.getvalue()


@pytest.fixture
def server(monkeypatch):
    seen = []

    def handle(request):
        seen.append(request)
        path = request.url.path
        if "speech-to-text" in path:
            return httpx.Response(200, json={"request_id": "1", "transcript": "auto 80",
                                             "language_code": "ta-IN"})
        if "text-to-speech" in path:
            return httpx.Response(200, json={"request_id": "1", "audios": [
                base64.b64encode(b"sound").decode()]})
        body = json.loads(request.content)
        name = body["response_format"]["json_schema"]["name"]
        content = {"tamil": "[PRICE]"} if name == "answer" else {
            "intent": "log", "item": "", "expenses": [{"kind": "expense", "amount": 80,
                                                       "category": "Transport"}]}
        return httpx.Response(200, json={
            "id": "1", "object": "chat.completion", "created": 1, "model": "sarvam-105b",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": json.dumps(content)}}],
            "usage": {"prompt_tokens": 900, "completion_tokens": 50, "total_tokens": 950}})

    monkeypatch.setattr(sarvam, "client", lambda: SarvamAI(
        api_subscription_key="test", httpx_client=httpx.Client(
            transport=httpx.MockTransport(handle))))
    return seen


def test_requests_pass_the_sdk(server):
    lines = []
    mark = sarvam.METER.set(lines)
    assert sarvam.transcribe(silence(6)) == "auto 80"
    assert sarvam.parse_expenses("auto 80", date(2026, 12, 26)).rows[0]["amount"] == 80
    assert sarvam.word_answer("bag", [{"meaning": "[PRICE] = the price"}]) == "[PRICE]"
    assert sarvam.speak("வணக்கம்") == b"sound"
    sarvam.METER.reset(mark)
    assert [x["call"] for x in lines] == ["hear", "read", "word", "speak"]
    assert lines[0]["rupees"] == pytest.approx(0.049)
    form = server[0].content
    assert b"saaras:v4" in form and config.STT_LANGUAGE.encode() in form and b"Swiggy" in form
    assert json.loads(server[1].content)["model"] == "sarvam-105b"
    assert json.loads(server[3].content)["speaker"] == "gokul_ta_narration"
