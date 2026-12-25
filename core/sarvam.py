"""All Sarvam API calls live here."""
import json
import os
from datetime import date

from sarvamai import SarvamAI

from config import CATEGORIES

SCHEMA = {
    "type": "object",
    "properties": {
        "expenses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number", "description": "Rupees"},
                    "category": {"type": "string", "enum": CATEGORIES},
                    "merchant": {"type": "string"},
                    "spent_on": {"type": "string", "description": "YYYY-MM-DD"},
                    "note": {"type": "string"},
                },
                "required": ["amount", "category", "merchant", "spent_on", "note"],
            },
        }
    },
    "required": ["expenses"],
}


def client() -> SarvamAI:
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])


def transcribe(audio: bytes) -> str:
    """Speech in an Indian language or code-mix to English text (max 30 s)."""
    resp = client().speech_to_text.transcribe(
        file=("note.wav", audio, "audio/wav"),
        model="saaras:v4",
        mode="translate",
    )
    return resp.transcript


def parse_expenses(text: str, today: date) -> list[dict]:
    resp = client().chat.completions(
        model="sarvam-105b",
        temperature=0,
        reasoning_effort="low",
        max_tokens=700,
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
                "Use an empty string for an unknown merchant. Reply with JSON only."
            )},
            {"role": "user", "content": text},
        ],
    )
    return clean(resp.choices[0].message.content or "", today)


def clean(raw: str, today: date) -> list[dict]:
    """Validate model output before it reaches the database."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < 0:
        return []
    try:
        items = json.loads(raw[start:end + 1]).get("expenses", [])
    except json.JSONDecodeError:
        return []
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
        category = item.get("category")
        out.append({
            "amount": amount,
            "category": category if category in CATEGORIES else "Other",
            "merchant": str(item.get("merchant") or ""),
            "spent_on": min(spent_on, today).isoformat(),
            "note": str(item.get("note") or ""),
        })
    return out
