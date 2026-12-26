"""All Sarvam API calls live here."""
import base64
import json
import os
import time
from dataclasses import dataclass, field
from datetime import date

from sarvamai import SarvamAI

import config
from config import CATEGORIES

SCHEMA = {
    "type": "object",
    "properties": {
        "expenses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number", "description": "Total paid, in rupees"},
                    "category": {"type": "string", "enum": CATEGORIES},
                    "merchant": {"type": "string", "description": "Shop or app name"},
                    "spent_on": {"type": "string", "description": "YYYY-MM-DD"},
                    "note": {"type": "string"},
                    "fee": {"type": "number",
                            "description": "Delivery fee if the user said one, else 0"},
                },
                "required": ["amount", "category", "merchant", "spent_on", "note", "fee"],
            },
        }
    },
    "required": ["expenses"],
}

SPEECH_RULES = (
    "The user speaks Tamil, Hindi or English, often mixed, and Tamil may be in Latin script. "
    "Number words are amounts: 'aayirathu irunooru' is 1200, 'onnara latcham' is 150000. "
    "If the user corrects an amount ('illa illa', 'no no'), keep only the corrected one. "
    "Leave out money that is not paid yet, and orders that did not happen. "
    "'nethu' is yesterday. 'munthaanethu' is the day before yesterday. "
    "Swiggy and Zomato are Restaurants. Blinkit, Zepto and Instamart are Groceries. "
    "'current bill' is Utilities."
)
BILL_RULES = (
    "The text comes from a photo of one bill. Return exactly one expense with the final total "
    "that was paid, after discount and tax. Do not list the items."
)


KEYTERMS = ["Swiggy", "Zomato", "Blinkit", "Zepto", "Instamart", "Uber", "Ola", "Rapido"]


@dataclass
class ParseResult:
    """status: ok = rows found, none = no expense said, failed = reply not readable."""
    rows: list[dict] = field(default_factory=list)
    status: str = "none"


def client() -> SarvamAI:
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], timeout=60)


def transcribe(audio: bytes, mode: str | None = None) -> str:
    """Speech to text (max 30 s). See STT_MODE in config.py."""
    resp = client().speech_to_text.transcribe(
        file=("note.wav", audio, "audio/wav"),
        model="saaras:v4",
        mode=mode or config.STT_MODE,
        language_code=config.STT_LANGUAGE,
        # shop names help the model; SDK 0.1.52 also sends "null" if this is left out
        keyterms=KEYTERMS,
    )
    return resp.transcript


def parse_expenses(text: str, today: date, bill: bool = False) -> ParseResult:
    """Text to rows. A cut or broken reply gets one more try, with more room."""
    result = ParseResult(status="failed")
    for max_tokens in (2000, 4000):    # hidden reasoning also uses up these tokens
        resp = client().chat.completions(
            model="sarvam-105b",
            temperature=0,
            reasoning_effort="low",
            max_tokens=max_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "expenses", "schema": SCHEMA},
            },
            messages=[
                {"role": "system", "content": (
                    "Extract every expense the user actually paid. "
                    f"Today is {today.isoformat()} ({today:%A}). "
                    f"Category must be one of: {', '.join(CATEGORIES)}. "
                    "Never invent an amount. If there is none, return an empty list. "
                    "Use an empty string for an unknown merchant. "
                    f"{BILL_RULES if bill else SPEECH_RULES} Reply with JSON only."
                )},
                {"role": "user", "content": text},
            ],
        )
        choice = resp.choices[0]
        result = clean(choice.message.content or "", today)
        if choice.finish_reason != "length" and result.status != "failed":
            return result
    return ParseResult(status="failed")


def clean(raw: str, today: date) -> ParseResult:
    """Validate model output before it reaches the check screen."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        return ParseResult(status="failed")
    try:
        data = json.loads(raw[start:end + 1])
    except json.JSONDecodeError:
        return ParseResult(status="failed")
    items = data.get("expenses")
    if not isinstance(items, list):
        return ParseResult(status="failed")
    out = []
    for item in items:
        try:
            amount = round(float(item["amount"]), 2)
        except (KeyError, TypeError, ValueError):
            continue
        if not 0 < amount < 10_000_000:
            continue
        try:
            spent_on = date.fromisoformat(item.get("spent_on", ""))
        except (TypeError, ValueError):
            spent_on = today
        try:
            fee = round(float(item.get("fee") or 0), 2)
        except (TypeError, ValueError):
            fee = 0
        category = item.get("category")
        out.append({
            "amount": amount,
            "category": category if category in CATEGORIES else "Other",
            "merchant": str(item.get("merchant") or ""),
            "spent_on": min(spent_on, today).isoformat(),
            "note": str(item.get("note") or ""),
            "fee": fee if 0 < fee <= amount else None,
        })
    if items and not out:
        return ParseResult(status="failed")
    return ParseResult(out, "ok" if out else "none")


def speak(text: str) -> bytes:
    """Tamil text to an MP3."""
    resp = client().text_to_speech.convert(
        text=text, language_code="ta-IN", model=config.TTS_MODEL,
        speaker=config.TTS_VOICE, output_audio_codec="mp3",
    )
    return b"".join(base64.b64decode(a) for a in resp.audios)


def read_bill(photo: bytes, mime: str, today: date, wait: int = 30) -> ParseResult:
    """Photo of a bill to one row. Sarvam reads it as a background job."""
    api = client().doc_ai
    name = "bill.png" if mime == "image/png" else "bill.jpg"
    job = api.parse(file=[(name, photo, mime)], output_format="md")
    end = time.monotonic() + wait
    while True:
        status = api.get_status(job.job_id).status
        if status in ("completed", "partially_completed"):
            break
        if status in ("failed", "rejected") or time.monotonic() > end:
            return ParseResult(status="failed")
        time.sleep(2)
    result = api.get_results(job.job_id)
    text = "\n".join(block.text or "" for doc in result.documents or []
                     for page in doc.pages or [] for block in page.blocks or [])
    return parse_expenses(text[:12000], today, bill=True) if text.strip() else ParseResult(
        status="failed")
