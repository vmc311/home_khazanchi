"""Names and lists you may want to change. Edit here; no other file needs it."""

APP_NAME = "Home Khazanchi"
TAGLINE = "Say what you spent, in your own language. Every Sunday, hear where your money leaked."

SPACE_NAME = "Our home"
MEMBERS = ["Me", "Partner"]      # used until the family fills in the setup form
LEDGER = "Home"                  # this app keeps home expenses only

CATEGORIES = [
    "Groceries", "Restaurants", "Transport", "Fuel", "Baby", "Rent", "EMI",
    "Utilities", "Shopping", "Health", "Entertainment", "Travel", "Education",
    "Other",                     # keep "Other" in the list
]

# Shop names decide the first three groups. Quick commerce is checked first,
# so "Swiggy Instamart" is not counted as food delivery.
SHOPS = {
    "Quick commerce": ["blinkit", "zepto", "instamart", "bigbasket now", "bb now",
                       "பிளிங்கிட்", "செப்டோ"],
    "Food delivery": ["swiggy", "zomato", "ஸ்விக்கி", "ஸ்விகி", "சொமேட்டோ"],
    "Cabs": ["uber", "ola", "rapido", "namma yatri", "உபர்", "ஊபர்", "ஓலா"],
}
# These categories form the other groups. All other categories are never leaks.
CATEGORY_GROUPS = {
    "Restaurants": "Eating out",
    "Shopping": "Shopping",
    "Entertainment": "Entertainment",
}
DELIVERY = ("Food delivery", "Quick commerce")

# Sarvam settings. Run check_tamil.py, then keep the better speech mode.
STT_MODE = "translate"           # "translate" (English text) or "codemix"
STT_LANGUAGE = "ta-IN"
TTS_MODEL = "bulbul:v4-flash"
TTS_VOICE = "gokul_ta_narration"
CALL_LIMIT = 30                  # Sarvam calls for each visit, to protect the credit
