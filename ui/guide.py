"""How to use: the same five steps, shown and read out in three languages."""
from functools import partial
from pathlib import Path

import streamlit as st

from core import lang, sarvam
from ui.common import Book, sarvam_call

LANGUAGES = {"English": "en", "हिन्दी": "hi", "தமிழ்": "ta"}
TABS = ["Home", "Plan", "Talk", "Track", "Improve"]
STEPS = {
    "en": ["See what's safe to spend, and steps that can help your goal.",
           "Add income, set budgets and choose what you're saving for.",
           "Say or type a spend, such as Auto 80, Swiggy 450. Check it and save.",
           "Compare your budget with what you actually spent, and catch overspending.",
           "Get reviews, pick changes and find deals on what you already pay for."],
    "hi": ["देखें कि कितना खर्च करना सुरक्षित है, और कौन से कदम आपके लक्ष्य में मदद करेंगे।",
           "आमदनी जोड़ें, बजट तय करें और चुनें कि आप किसके लिए बचत कर रहे हैं।",
           "खर्च बोलें या लिखें, जैसे ऑटो 80, स्विगी 450। जाँचें और सेव करें।",
           "अपने बजट की तुलना असली खर्च से करें, और ज़्यादा खर्च पकड़ें।",
           "समीक्षा पाएँ, बदलाव चुनें और जिन चीज़ों के पैसे देते हैं उन पर ऑफ़र देखें।"],
    "ta": ["பாதுகாப்பாக எவ்வளவு செலவிடலாம், இலக்குக்கு உதவும் படிகள் என்ன என்று பாருங்கள்.",
           "வருமானத்தைச் சேர்த்து, பட்ஜெட் அமைத்து, எதற்காகச் சேமிக்கிறீர்கள் என்று தேர்வு செய்யுங்கள்.",
           "செலவைச் சொல்லுங்கள் அல்லது எழுதுங்கள், உதாரணமாக ஆட்டோ 80, ஸ்விக்கி 450. சரிபார்த்துச் சேமியுங்கள்.",
           "பட்ஜெட்டை உண்மையான செலவுடன் ஒப்பிட்டு, அதிகச் செலவைக் கண்டுபிடியுங்கள்.",
           "மதிப்பாய்வு பெறுங்கள், மாற்றங்களைத் தேர்ந்தெடுங்கள், சலுகைகளைக் கண்டறியுங்கள்."],
}


def marker(book: Book) -> Path:
    return Path(f"{book.path}.noguide")


def never(book: Book) -> None:
    if st.session_state["guide-never"]:
        marker(book).touch()
    else:
        marker(book).unlink(missing_ok=True)


@st.dialog("How to use")
def show(book: Book) -> None:
    default = list(LANGUAGES.values()).index(lang.current())
    choice = st.radio("Language", list(LANGUAGES), index=default, horizontal=True, key="guide-lang")
    code = LANGUAGES[choice]
    for n, (tab, what) in enumerate(zip(TABS, STEPS[code]), 1):
        st.markdown(f"**{n}. {tab}**: {what}")
    if st.button("Read it to me", icon=":material/volume_up:", width="stretch"):
        script = " ".join(f"{tab}. {what}" for tab, what in zip(TABS, STEPS[code]))
        key = f"guide-audio-{code}"
        if key not in st.session_state:
            if sound := sarvam_call(partial(sarvam.speak, code=code), script, book=book):
                st.session_state[key] = sound
        if key in st.session_state:
            st.audio(st.session_state[key], format="audio/mpeg", autoplay=True)
    st.checkbox("Never show again", value=marker(book).exists(), key="guide-never",
                on_change=never, args=(book,))
    if st.button("Got it", type="primary", width="stretch"):
        st.rerun()
