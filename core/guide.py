"""What the "How to use" guide says, one line for each scene. The sound is made once, not for each visit."""
from pathlib import Path

AUDIO = Path(__file__).parent.parent / "assets" / "guide"
LANGUAGES = {"ta": "தமிழ்", "hi": "हिन्दी", "kn": "ಕನ್ನಡ", "en": "English"}
SCENES = ("talk", "check", "ask", "buy", "review")
LINES = {
    "ta": ("வணக்கம், நான் உங்கள் கஜான்சி. இந்தக் காசைத் தொட்டு, என்ன செலவு பண்ணீங்கன்னு சொல்லுங்க.",
           "நான் எழுதிக்கிறேன். சரியா இருக்கான்னு பாத்துட்டு, சேமிங்க.",
           "உங்க செலவு பத்தி, உங்க மொழியிலயே கேளுங்க.",
           "ஏதாவது வாங்குறதுக்கு முன்னாடி, வாங்கலாமான்னு கேளுங்க.",
           "ஒவ்வொரு ஞாயிறும், எங்க கூடுதலா செலவாச்சுன்னு சொல்றேன்."),
    "hi": ("नमस्ते, मैं आपका खजांची हूँ। सिक्के को छूकर बताइए, आपने क्या खर्च किया।",
           "मैं लिख लेता हूँ। एक बार देख लीजिए, फिर सेव कीजिए।",
           "अपने खर्च के बारे में, अपनी भाषा में पूछिए।",
           "कुछ खरीदने से पहले, मुझसे पूछिए, ले सकते हैं क्या?",
           "हर रविवार मैं बताता हूँ, कहाँ ज़्यादा खर्च हुआ।"),
    "kn": ("ನಮಸ್ಕಾರ, ನಾನು ನಿಮ್ಮ ಖಜಾಂಚಿ. ಈ ನಾಣ್ಯ ಮುಟ್ಟಿ, ಏನು ಖರ್ಚು ಮಾಡಿದ್ರಿ ಅಂತ ಹೇಳಿ.",
           "ನಾನು ಬರೆದುಕೊಳ್ತೀನಿ. ಸರಿಯಾಗಿದೆಯಾ ಅಂತ ನೋಡಿ, ಸೇವ್ ಮಾಡಿ.",
           "ನಿಮ್ಮ ಖರ್ಚಿನ ಬಗ್ಗೆ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲೇ ಕೇಳಿ.",
           "ಏನಾದ್ರೂ ತಗೊಳ್ಳೋ ಮುಂಚೆ, ತಗೋಬಹುದಾ ಅಂತ ನನ್ನನ್ನ ಕೇಳಿ.",
           "ಪ್ರತಿ ಭಾನುವಾರ, ಎಲ್ಲಿ ಜಾಸ್ತಿ ಖರ್ಚಾಯ್ತು ಅಂತ ಹೇಳ್ತೀನಿ."),
    "en": ("Hello, I am your khazanchi. Tap the coin, and say what you spent.",
           "I write it down. Check it, then save.",
           "Ask about your spending, in your own language.",
           "Before you buy something, ask me if it fits.",
           "Every Sunday, I tell you where you spent more than usual."),
}


def clip(code: str, i: int) -> bytes | None:
    path = AUDIO / f"{code}-{i + 1}.mp3"
    return path.read_bytes() if path.exists() else None
