"""Save the demo review as an MP3, so the demo still speaks if Sarvam is slow.

Run it once with your key, listen to the file, then commit assets/audio.
Run it again after you change the Tamil script, the voice or the demo data.
"""
import hashlib
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

import config
from core import db, demo, review, sarvam, speech


def demo_script(today: date) -> str:
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / "demo.db")
        demo.build(path, today)
        week = review.review_week(today)
        return speech.review_script(review.facts(
            db.load(path), week, demo.FAMILY, db.quiet_days(path), db.goal_moves(path),
            db.load_step(week - timedelta(weeks=1), path)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")      # Windows cannot print Tamil to a file else
    load_dotenv()
    if not os.environ.get("SARVAM_API_KEY"):
        raise SystemExit("The Sarvam key is missing. Put it in the .env file.")
    script = demo_script(date.today())
    name = hashlib.sha256(f"{config.TTS_MODEL}{config.TTS_VOICE}{script}".encode()).hexdigest()
    out = Path(__file__).parent / "assets" / "audio" / f"{name[:24]}.mp3"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(sarvam.speak(script))
    print(script, "\n\nSaved", out)
