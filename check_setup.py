"""Run once to confirm your Sarvam key works. It makes one small text call and one voice call."""
import os
import sys
from datetime import date

from dotenv import load_dotenv

from core import sarvam

sys.stdout.reconfigure(encoding="utf-8")      # Windows cannot print Tamil to a file else
load_dotenv()
key = os.environ.get("SARVAM_API_KEY", "").strip()
if not key or key in ("paste_your_key_here", "YOUR API KEY HERE"):
    raise SystemExit("No key found. Put it in the .env file and save the file.")
result = sarvam.parse_expenses("I paid 250 for an auto today", date.today())
print("Text:", result.status, result.rows)
sound = sarvam.speak("வணக்கம். எண்பது ரூபாய்.")
print("Voice:", len(sound), "bytes of MP3")
print("OK" if result.rows and sound else "The key works, but one reply was empty.")
