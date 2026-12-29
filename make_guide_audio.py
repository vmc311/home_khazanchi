"""Make the voice of the "How to use" guide with Bulbul. Run it again after a change in core/guide.py."""
import base64
import sys

from dotenv import load_dotenv

load_dotenv()
import config                                   # noqa: E402
from core import guide, lang, sarvam            # noqa: E402

guide.AUDIO.mkdir(parents=True, exist_ok=True)
for code, lines in guide.LINES.items():
    if sys.argv[1:] and code not in sys.argv[1:]:
        continue
    for n, text in enumerate(lines, 1):
        out = sarvam.client().text_to_speech.convert(
            text=text, language_code=f"{code}-IN", model=config.TTS_MODEL,
            speaker=lang.VOICES.get(code, config.TTS_VOICE), output_audio_codec="mp3",
            request_options={"max_retries": 2, "timeout_in_seconds": 25})
        (guide.AUDIO / f"{code}-{n}.mp3").write_bytes(base64.b64decode("".join(out.audios)))
        print(code, n, "ok")
