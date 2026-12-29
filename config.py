"""Names and lists you may want to change. Edit here; no other file needs it."""

APP_NAME = "Home Khazanchi"
TAGLINE = "Say what you spent, in your own language. Every Sunday, hear where you spent more than usual."

SPACE_NAME = "Our home"
MEMBERS = ["Me", "Partner"]      # used until the family fills in the setup form
LEDGER = "Home"                  # this app keeps home expenses only

CATEGORIES = [
    "Groceries", "Restaurants", "Transport", "Fuel", "Baby", "Rent", "EMI",
    "Utilities", "Shopping", "Health", "Entertainment", "Travel", "Education", "Family",
    "Other",                     # keep "Other" in the list
]

INCOME = ["Salary", "Business", "Interest", "Refund", "Gift received", "Other income"]
KINDS = {"expense": "Expense", "income": "Income", "transfer": "Transfer"}
ACCOUNT_KINDS = {"bank": "Bank account", "card": "Credit card", "upi": "UPI or wallet",
                 "cash": "Cash", "invest": "Investment"}
ICONS = {
    "Groceries": "🧺", "Restaurants": "🍛", "Transport": "🛺", "Fuel": "⛽", "Baby": "🍼",
    "Rent": "🏠", "EMI": "🏦", "Utilities": "💡", "Shopping": "🛍️", "Health": "💊",
    "Entertainment": "🎬", "Travel": "🧳", "Family": "👪", "Education": "🎒", "Salary": "💰", "Business": "🏪",
    "Interest": "🪙", "Refund": "↩️", "Gift received": "🎁",
    "bank": "🏦", "card": "💳", "upi": "📱", "cash": "💵", "invest": "🌱", "transfer": "🔁",
}
PLAIN_ICON = "🏷️"               # any other category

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
STT_LANGUAGE = "unknown"        # Sarvam finds the language
TTS_MODEL = "bulbul:v4-flash"
TTS_VOICE = "gokul_ta_narration"
CALL_LIMIT = 60                  # Sarvam calls for each visit, to protect the credit

# Limits for one family in one day. The demo book has only the visit limit.
DAILY_LIMITS = {"hear": 30, "ask": 10}

# Categories that are needs. The app never slows down a need.
NEEDS = {"Groceries", "Fuel", "Baby", "Rent", "EMI", "Utilities", "Health", "Education"}

# Sarvam list prices in rupees, before GST. Checked on 26 Dec 2026:
# https://docs.sarvam.ai/api/getting-started/pricing
PRICES = {"hear_second": 0.49 / 60, "token_in": 10 / 1e6, "token_out": 25 / 1e6,
          "speak_letter": 2 / 1000, "bill_page": 0.50}
