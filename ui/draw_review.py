"""The drawn parts of the review. Each function returns HTML, with all text escaped."""
from core import speech
from core.ledger import rupees
from ui import signals
from ui.parts import escape

CSS = """
.st-key-screen-Review .stHeading,.st-key-saving-Overview .stHeading{padding-block-end:8px}
.st-key-pane-hero .sig-line{margin-block-start:4px}
.leak-drops{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:8px;margin-block:12px 0;text-align:center}
.leak-drops>div{display:grid;grid-template-rows:64px auto auto;justify-items:center;align-content:start}
.leak-drops img{block-size:auto;align-self:end}
.leak-drops b{font-size:1.25rem;font-weight:700;line-height:1.3;margin-block-start:6px;font-variant-numeric:tabular-nums}
.leak-drops span{font-size:.9375rem;line-height:1.3;color:var(--muted);overflow-wrap:anywhere}
.say-line{display:flex;align-items:center;gap:12px;font-weight:600;line-height:1.35}
.say-line>img{flex:none;inline-size:32px;block-size:32px}
.say-line>div{flex:1;min-inline-size:0;overflow-wrap:anywhere}
.say-line small{display:block;font-weight:500;line-height:1.4}
.say-line b{font-size:1.125rem;font-weight:700;font-variant-numeric:tabular-nums}
.leak-rows{display:grid;gap:14px;margin-block-start:10px}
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
"""


def hero(leaks: list[dict], dates: str) -> str:
    """The answer first: all leaks together, then one drop for each. More money, a larger drop."""
    if not leaks:
        return signals.signal("leak", "No large leak", word=dates)
    top = max(x["amount"] for x in leaks)
    drops = ""
    for x in leaks:
        # the area follows the amount, so the side follows its root
        side = max(64 * (x["amount"] / top) ** .5, 16) if top else 16
        drop = signals.DROP.replace("<img ", f'<img style="inline-size:{side:.0f}px" ', 1)
        drops += (f"<div>{drop}"
                  f'<b>{rupees(x["amount"])}</b><span>{escape(x["group"])}</span></div>')
    return (signals.signal("leak", "", sum(x["amount"] for x in leaks), "to look at", word=dates)
            + f'<div class="leak-drops">{drops}</div>')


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


def leak(x: dict, when: str = "this week") -> str:
    """Where the amount comes from. The largest payment of a repeat is not in it."""
    if x["reason"] == "repeat":
        text = (f"{x['orders']} times for {rupees(x['week'])}, "
                f"without the largest ({rupees(x['week'] - x['amount'])}).")
    else:
        text = f"{rupees(x['week'])} {when}."
    text += (" No usual yet. It needs two earlier weeks." if x["usual"] is None
             else f" Usual: {rupees(x['usual'])}.")
    if x["fees"]:
        text += f" Delivery fees you told me: {rupees(x['fees'])}."
    return line(signals.DROP, x["group"], text, x["amount"])


def leaks(rows: list[dict], when: str = "this week") -> str:
    return (title("Where money leaked") + '<div class="leak-rows">'
            + ("".join(leak(x, when) for x in rows)
               or line(signals.DROP, "Nothing stands out", "No kind of spending looks high enough to check."))
            + "</div>")


def total(rows: list[tuple[str, str]]) -> str:
    """A small sum. The last line is the result."""
    return '<div class="sum">' + "".join(
        f"<div><span>{escape(k)}</span><b>{escape(v)}</b></div>" for k, v in rows) + "</div>"


def split(all_spent: float, can_leak: float) -> str:
    """Why the coins show less than all the spending."""
    return total([("Kinds that can leak", rupees(can_leak)),
                  ("Everything else", rupees(all_spent - can_leak)),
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
