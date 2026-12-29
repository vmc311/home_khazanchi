"""The family's language, found from what they say or type. Nobody is asked."""
import re

import streamlit as st

NAMES = {"ta": "Tamil", "hi": "Hindi", "kn": "Kannada", "en": "English"}
VOICES = {"hi": "aditya_hi_conversational", "kn": "chetan_kn_conversation",
          "en": "aditya_hi_conversational"}      # Tamil: config.TTS_VOICE
HINGLISH = r"\b(ka|ke|ki|mein|diya|diye|kharch|kitna|hai|liya|kharida|kiya|aaj|kal|rupaye|doodh|sabzi)\b"
TANGLISH = r"\b(ku|la|vaangalama|vaanganum|evlo|paal|kaaikari|naan|innaiku)\b"
KANGLISH = r"\b(ge|eshtu|estu|ivattu|ivat|ninne|haalu|tarakari|kottu|kotte|maadide|maadidvi|kharchaytu|tagonde|tagobahuda|tagolbahuda|beku)\b"
ENGLISH = r"\b(how|what|can|did|spent|paid|bought|the|we|for|on)\b"


def current() -> str:
    return st.session_state.get("lang", "ta")


def name() -> str:
    return NAMES[current()]


def heard(code) -> None:
    """code: the language that speech-to-text found, such as hi-IN."""
    if isinstance(code, str) and code[:2] in NAMES:
        st.session_state["lang"] = code[:2]


def typed(text: str) -> None:
    low = text.lower()
    if re.search("[\u0c80-\u0cff]", text) or re.search(KANGLISH, low):
        heard("kn")
    elif re.search("[\u0900-\u097f]", text) or re.search(HINGLISH, low):
        heard("hi")
    elif re.search("[\u0b80-\u0bff]", text) or re.search(TANGLISH, low):
        heard("ta")
    elif re.search(ENGLISH, low):
        heard("en")
