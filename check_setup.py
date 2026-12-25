"""Run once to confirm your Sarvam key works."""
import os
from datetime import date

from dotenv import load_dotenv

from core import sarvam

load_dotenv()
key = os.environ.get("SARVAM_API_KEY", "")
if not key or key == "paste_your_key_here":
    raise SystemExit("No key found. Put it in the .env file and save the file.")
rows = sarvam.parse_expenses("I paid 250 for an auto today", date.today())
print("Sarvam replied:", rows)
print("OK" if rows else "Key works, but no expense was read. Send this output to Claude.")
