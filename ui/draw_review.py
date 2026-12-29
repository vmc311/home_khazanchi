"""The drawn parts of the review. Each function returns HTML, with all text escaped."""
from core import speech
from core.ledger import rupees
from ui import signals
from ui.parts import escape

CSS = """
.st-key-screen-Review .stHeading,.st-key-saving-Overview .stHeading{padding-block-end:8px}
.st-key-pane-hero .sig-line{margin-block-start:4px}
.extra-rows{display:grid;gap:12px;margin-block:14px 4px}
.extra-rows .pair{font-weight:600}.extra-rows .pair b{font-size:1.125rem;font-weight:700}
.extra-bar{display:flex;gap:2px;block-size:14px;margin-block-start:4px}
.extra-bar i{border-radius:4px;background:var(--off);min-inline-size:2px}
.extra-bar i.more{background:#3a74c9}
.st-key-pane-win{padding:12px 20px!important}
.spoken-lines{display:grid;gap:10px;margin-block-start:8px}
.spoken-lines p{margin:0!important;line-height:1.7}.spoken-lines small{display:block;line-height:1.4}
.say-line{display:flex;align-items:center;gap:12px;font-weight:600;line-height:1.35}
.say-line>img{flex:none;inline-size:32px;block-size:32px}
.say-line>div{flex:1;min-inline-size:0;overflow-wrap:anywhere}
.say-line small{display:block;font-weight:500;line-height:1.4}
.say-line b{font-size:1.125rem;font-weight:700;font-variant-numeric:tabular-nums}
.say-rows{display:grid;gap:14px;margin-block-start:10px}
.say-title{font-size:1.125rem;font-weight:650;line-height:1.3}
.sum{display:grid;font-size:.9375rem}
.sum div{display:flex;justify-content:space-between;gap:12px;padding-block:5px;color:var(--muted)}
.sum b{color:var(--ink);font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap}
.sum div:last-child{border-block-start:1.5px solid var(--faint);color:var(--ink);font-weight:650}
.range{margin-block:12px 4px;font-size:.9375rem;line-height:1.3}
.range>span{display:block;position:relative;inline-size:max-content;max-inline-size:100%}
.range .week{font-weight:650}
.range .line{position:relative;block-size:18px;margin-block:8px;border-radius:9px;background:var(--off)}
.range .band{position:absolute;inset-block:0;border-radius:6px;background:var(--faint)}
.range .pin{position:absolute;inset-block:-7px;inline-size:5px;border-radius:3px;background:var(--ink);
  box-shadow:0 0 0 2px var(--pane)}
/* the player is above the tab bar and its fade, so its captions stay in view while the page moves */
.st-key-player{position:fixed!important;z-index:100;inset-inline:0;margin-inline:auto;
  inset-block-end:calc(86px + var(--lift,0px) + env(safe-area-inset-bottom));inline-size:min(100vw - 24px,32rem)!important;max-inline-size:none!important}
.stMainBlockContainer:has(.st-key-player){padding-block-end:calc(360px + var(--lift,0px) + env(safe-area-inset-bottom))}
.spoken{outline:3px solid #3a74c9;outline-offset:3px}
"""


def hero(facts: dict, dates: str) -> str:
    """The answer first: the total extra, then one bar for each kind, its usual part in grey."""
    rows, often = facts["leaks"], facts["often"]
    if not rows:
        if facts["new"]:
            return signals.signal("extra", "No usual week yet", note="It needs two earlier weeks.",
                                  word=dates) + habits(often)
        return signals.signal("extra", "No large extra", word=dates)
    top = max(x["week"] for x in rows)
    bars = "".join(
        f'<div><div class="pair"><span>{escape(x["group"])}</span><b>+{rupees(x["amount"])}</b></div>'
        f'<div class="extra-bar" aria-hidden="true"><i style="inline-size:{x["usual"] / top:.1%}"></i>'
        f'<i class="more" style="inline-size:{x["amount"] / top:.1%}"></i></div></div>' for x in rows)
    return (signals.signal("extra", "", speech.extra(facts), "more than usual",
                           "Grey is your usual week.", dates)
            + f'<div class="extra-rows">{bars}</div>')


def habits(rows: list[dict]) -> str:
    """Many orders that are not extra. They have no part in the total."""
    return ('<div class="say-rows">' + "".join(line("", x["group"], speech.habit_text(x) + ".")
                                               for x in rows) + "</div>") if rows else ""


def title(text: str) -> str:
    return f'<div class="say-title">{escape(text)}</div>'


def line(icon: str, text: str, small: str = "", amount: float | None = None) -> str:
    """The object, one short sentence, and what explains it."""
    under = f"<small>{escape(small)}</small>" if small else ""
    last = f"<b>{rupees(amount)}</b>" if amount is not None else ""
    return f'<div class="say-line">{icon}<div>{escape(text)}{under}</div>{last}</div>'


def win(facts: dict) -> str:
    return line(signals.COIN, speech.win_text(facts))


def last_step(result: dict) -> str:
    """A step that worked is a win, so it has the coin. Any other result stays plain."""
    worked = result["status"] == "lower"
    name = "Your step worked" if worked else "Your last step"
    # the title already says the first sentence
    return line(signals.COIN if worked else "", name,
                speech.last_step_text(result).removeprefix(f"{name}. "))


def extra(x: dict, when: str = "this week") -> str:
    """Where the amount comes from."""
    text = f"{rupees(x['week'])} {when}, in {x['orders']} {'order' if x['orders'] == 1 else 'orders'}."
    text += f" Usual: {rupees(x['usual'])}."
    if x["fees"]:
        text += f" Delivery fees you told me: {rupees(x['fees'])}."
    return line(signals.UP, x["group"], text, x["amount"])


def extras(facts: dict, when: str = "this week") -> str:
    rows = "".join(extra(x, when) for x in facts["leaks"]) or line(
        "", "Nothing stands out", "No kind of spending is far above your usual." if not facts["new"]
        else "No usual week yet, so there is nothing to compare.")
    return (title("Where the extra is") + f'<div class="say-rows">{rows}</div>'
            + (title("Often, but not extra") + habits(facts["often"]) if facts["often"] else ""))


def spoken(lines: list[dict]) -> str:
    return '<div class="spoken-lines">' + "".join(
        f'<div><p lang="ta">{escape(x["ta"])}</p><small>{escape(x["en"])}</small></div>'
        for x in lines) + "</div>"


def total(rows: list[tuple[str, str]]) -> str:
    """A small sum. The last line is the result."""
    return '<div class="sum">' + "".join(
        f"<div><span>{escape(k)}</span><b>{escape(v)}</b></div>" for k, v in rows) + "</div>"


def split(all_spent: float, watched: float) -> str:
    """Why the coins show less than all the spending."""
    return total([("Delivery, cabs, eating out, shopping, fun", rupees(watched)),
                  ("Everything else", rupees(all_spent - watched)),
                  ("All spending", rupees(all_spent))])


def week_range(value: float, low: float, high: float, when: str = "this week") -> str:
    """The range as a band on a line from zero, and a pin where the week falls."""
    place = "Above" if value > high else "Below" if value < low else "Inside"
    top = max(value, high) * 1.1 or 1

    def at(x: float) -> float:
        return x / top * 100

    def label(x: float, text: str, kind: str) -> str:
        # moving back by the same share keeps the words inside the pane at both ends
        return (f'<span class="{kind}" style="inset-inline-start:{at(x):.1f}%;'
                f'transform:translateX(-{at(x):.1f}%)">{escape(text)}</span>')
    return (title(f"{place} your range {when}") + '<div class="range">'
            f"{label(value, f'{when.capitalize()}: {rupees(value)}', 'week')}"
            f'<div class="line" aria-hidden="true"><i class="band" style="inset-inline-start:{at(low):.1f}%;'
            f'inline-size:{at(high) - at(low):.1f}%"></i>'
            f'<i class="pin" style="inset-inline-start:calc({at(value):.1f}% - 2.5px)"></i></div>'
            f"{label((low + high) / 2, f'Range: {rupees(low)} to {rupees(high)}', 'band-words')}</div>")
