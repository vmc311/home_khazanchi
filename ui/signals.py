"""One look for each kind of insight, used on every page, so the eye knows it before it reads.

Extra spending is an arrow up, a deal is a price tag, a win is a coin, and a bill is a calendar page.
Each function returns HTML. All user text goes through html.escape.
"""
import re
from html import escape

from core.ledger import rupees
from ui.parts import COIN, picture
from ui.voice import SPARK_PATH

# white on this blue has 4.6:1, and the badge has 3:1 on a light and on a dark pane
UP = picture('<svg viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="#3a74c9"/>'
             '<path d="M20 30V11M12 18.500L20 10.500l8 8" fill="none" stroke="#fff" stroke-width="4" '
             'stroke-linecap="round" stroke-linejoin="round"/></svg>', 'width="40" height="40"')
TAG = picture('<svg viewBox="0 0 40 40"><path d="M5 7a3 3 0 0 1 3-3h12l16 16a3 3 0 0 1 0 4L24 36a3 3 0 0 1-4 0L5 20z" '
              'fill="#0b8a3e"/><circle cx="13" cy="12" r="3" fill="#fff"/><path d="M17 23l6-6M21 27l6-6" '
              'stroke="#c9f2d8" stroke-width="2.500" stroke-linecap="round"/></svg>', 'width="40" height="40"')
PAGE = picture('<svg viewBox="0 0 40 40"><rect x="5" y="7" width="30" height="29" rx="6" fill="#fff" '
               'stroke="#c9cad1" stroke-width="1.500"/><path d="M5 17v-4a6 6 0 0 1 6-6h18a6 6 0 0 1 6 6v4z" '
               'fill="#f3685f"/><path d="M13 4v6M27 4v6" stroke="#808086" stroke-width="3" stroke-linecap="round"/>'
               '<path d="M12 24h16M12 29h10" stroke="#808086" stroke-width="2.500" stroke-linecap="round"/></svg>',
               'width="40" height="40"')

# the mark of Sarvam's work: only where a model heard, read or speaks, never on a sum by Python
SPARK = picture(f'<svg viewBox="0 0 24 24"><path d="{SPARK_PATH}" fill="#E0A11C"/></svg>', 'width="16" height="16"')

KINDS = {"extra": (UP, "Extra"), "deal": (TAG, "Deal"), "win": (COIN, "Win"), "bill": (PAGE, "Bill")}

CSS = """
.ai{display:flex;align-items:center;gap:7px;font-size:.9375rem;font-weight:600;line-height:1.3;color:var(--muted)}
.ai img{flex:none;inline-size:16px;block-size:16px}
.ai strong{color:var(--ink);font-weight:700}
.sig-top{display:flex;align-items:center;gap:10px}
.sig-top img{inline-size:36px;block-size:36px;flex:none}
.sig-kind{font-size:.9375rem;font-weight:650;color:var(--muted)}
.sig-line{font-size:1.25rem;font-weight:650;line-height:1.3;letter-spacing:-.01em;margin-block-start:8px;overflow-wrap:anywhere}
.sig-line b{font-size:2rem;font-weight:700;line-height:1.1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.sig-note{margin:4px 0 0!important;font-size:.9375rem;line-height:1.45;color:var(--muted)}
.sig-price{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin-block-start:8px;font-variant-numeric:tabular-nums}
.sig-price s{font-size:1.125rem;color:var(--muted)}
.sig-price b{font-size:2rem;font-weight:700;line-height:1.1;letter-spacing:-.03em}
.sig-price span{font-size:.9375rem;color:var(--muted)}
.heard{font-size:1.25rem;font-weight:550;line-height:1.75;margin:0!important}
.heard mark{background:none;color:inherit;font-weight:700;text-decoration:underline;text-decoration-thickness:3px;
  text-underline-offset:5px;text-decoration-color:var(--good)}
.got{display:grid;gap:0;margin-block-start:8px}
.got>div{display:grid;grid-template-columns:auto minmax(0,1fr) auto;column-gap:12px;align-items:center;padding-block:10px}
.got>div+div{border-block-start:1px solid var(--line)}
.got i{grid-row:1/3;font-style:normal;font-size:1.75rem;line-height:1}
.got strong{font-weight:650;overflow-wrap:anywhere}
.got b{grid-row:1/3;grid-column:3;font-size:1.25rem;font-weight:700;font-variant-numeric:tabular-nums}
.got small{grid-column:2}
"""


def ai(words: str) -> str:
    """A quiet line that says: Sarvam did this."""
    return f'<div class="ai">{SPARK}<span>{escape(words)}</span></div>'


POWERED = f'<div class="ai by">{SPARK}<span>Powered by <strong>Sarvam</strong></span></div>'


def top(kind: str, word: str = "") -> str:
    """The object and its name. The word is there because a picture alone is not clear to all."""
    icon, name = KINDS[kind]
    return f'<div class="sig-top">{icon}<span class="sig-kind">{escape(word or name)}</span></div>'


def signal(kind: str, before: str, amount: float | None = None, after: str = "",
           note: str = "", word: str = "") -> str:
    """One insight: signal("extra", "", 1740, "more than usual", "Mostly food delivery")."""
    number = f"<b>{rupees(amount)}</b>" if amount is not None else ""
    line = " ".join(x for x in (escape(before), number, escape(after)) if x)
    small = f'<p class="sig-note">{escape(note)}</p>' if note else ""
    return f'{top(kind, word)}<div class="sig-line">{line}</div>{small}'


def price(old: float, new: float, unit: str = "a year") -> str:
    """The old price struck out, next to the new one. Screen readers get both words."""
    return (f'<div class="sig-price"><s aria-label="Now {rupees(old)}">{rupees(old)}</s>'
            f'<b aria-label="With the deal {rupees(new)}">{rupees(new)}</b><span>{escape(unit)}</span></div>')


def heard(sentence: str, rows: list[dict]) -> str:
    """The family's own sentence, with the words that became an entry marked."""
    found = set()
    for r in rows:
        if r.get("amount"):
            plain = f"{r['amount']:.2f}".removesuffix(".00")
            found |= {plain, rupees(r["amount"]).removeprefix("₹")}      # 1200 or 1,200
        if r.get("merchant"):
            found.add(str(r["merchant"]))
    if not found:
        return f'<p class="heard">“{escape(sentence)}”</p>'
    words = "|".join(re.escape(w) for w in sorted(found, key=len, reverse=True))
    parts = re.split(rf"(?<!\w)({words})(?!\w)", sentence, flags=re.IGNORECASE)
    out = "".join(f"<mark>{escape(p)}</mark>" if i % 2 else escape(p) for i, p in enumerate(parts))
    return f'<p class="heard">“{out}”</p>'


def got(rows: list[tuple[str, str, str, float | None]]) -> str:
    """What the app made of it. Each row: icon, name, category, amount."""
    return '<div class="got">' + "".join(
        f'<div><i aria-hidden="true">{escape(icon)}</i><strong>{escape(name)}</strong>'
        f"<b>{rupees(value) if value else '?'}</b><small>{escape(kind)}</small></div>"
        for icon, name, kind, value in rows) + "</div>"
