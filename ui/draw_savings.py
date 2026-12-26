"""The drawn parts of the Savings page. Each function returns HTML, with all text escaped."""
import math
from datetime import date, timedelta
from html import escape

from core.ledger import rupees
from core.savings import Dated, Picture, range_text, share, short

CSS = """
/* on the overview, the recording form is a part of the goal card, not a pane in a pane */
.st-key-pane-save-goal [data-testid=stExpander] details,.st-key-pane-save-goal [data-testid=stForm]{
  background:none;border:0!important;border-radius:0!important;box-shadow:none;padding:0}
.st-key-pane-save-goal [data-testid=stExpander] summary{min-block-size:48px;padding-inline:0;align-items:center;background:none!important;border:0!important}
.st-key-pane-save-goal [data-testid=stExpanderDetails]{padding:4px 0 0}
[class*="st-key-pane-save-"] h3{font-size:1.125rem!important}
[class*="st-key-pane-save-"] .stButton button{border-color:var(--line)}
.saverow{padding-block:8px}
.saverow .pair{flex-wrap:wrap;row-gap:0}.saverow .pair span{overflow-wrap:anywhere;min-inline-size:0}
.saverow .pair b{margin-inline-start:auto}
.bar{display:flex;block-size:16px;margin-block:6px 4px;border-radius:5px;background:var(--off);overflow:hidden}
.bar i{flex:none;min-inline-size:3px}
.sure{background:var(--ink)}
.owed .sure{background:var(--faint)}
.maybe{background:repeating-linear-gradient(135deg,var(--ink) 0 2px,var(--pane) 2px 6px)}
.owed .maybe{background:repeating-linear-gradient(135deg,var(--faint) 0 2px,var(--pane) 2px 6px)}
.key{display:flex;gap:10px;align-items:flex-start;padding-block-start:8px}
.key i{flex:none;inline-size:28px;block-size:14px;border-radius:4px;margin-block-start:4px;box-shadow:0 0 0 1px var(--faint)}
.cells{display:flex;gap:4px;margin-block:12px 6px}
.cells i{flex:1;block-size:26px;border-radius:5px;
  background:linear-gradient(90deg,var(--good) var(--f),var(--off) var(--f))}
.cells i:dir(rtl){background:linear-gradient(270deg,var(--good) var(--f),var(--off) var(--f))}
.next{display:flex;gap:18px;align-items:center;padding-block:10px 4px}
.next .cal{flex:0 0 84px}.next .cal b{font-size:1.75rem;padding-block-start:8px}
.next .mid{overflow-wrap:anywhere;font-size:1.25rem}
.year{position:relative;block-size:58px;margin:8px 10px 6px}
.year::before{content:"";position:absolute;inset-inline:-10px;inset-block-start:13px;block-size:4px;border-radius:4px;background:var(--off)}
.year .mark{position:absolute;inset-block-start:6px;inset-inline-start:var(--at);margin-inline-start:-9px}
.year small{position:absolute;inset-block-start:32px;inset-inline-start:var(--at);transform:translateX(-50%);white-space:nowrap}
.year small:first-of-type{inset-inline-start:-10px;transform:none}
.year small:last-of-type{inset-inline:auto -10px;transform:none}
.mark{display:block;flex:none;inline-size:18px;block-size:18px;box-sizing:border-box;box-shadow:0 0 0 3px var(--pane)}
.mark.own{background:var(--ink);border-radius:50%}
.mark.owe{background:var(--faint);border-radius:3px}
.mark.cover{background:var(--pane);border:4px solid var(--ink);border-radius:50%}
.dated{display:flex;gap:14px;padding-block:12px;border-block-start:1px solid var(--line)}
.dated:first-child{border:0}
.dated>.mark{margin-block-start:3px}.dated>div{flex:1;min-inline-size:0;overflow-wrap:anywhere}
.dated b{font-weight:650}.dated small{display:block}
"""
MOST_CELLS = 12
YEAR = 365


def between(low: float, high: float) -> str:
    """One exact amount, or a range in short words. A range is never shown as one number."""
    def say(value):
        return short(value) if value >= 0 else "−" + short(-value)
    return rupees(round(low)) if low == high else f"{say(low)} to {say(high)}"


def bar(low: float, high: float, top: float) -> str:
    """Solid up to the lowest amount, striped up to the highest one."""
    def piece(name, size):
        return f'<i class="{name}" style="inline-size:{size / top:.1%}"></i>' if size > 0 else ""
    inside = piece("sure", low) + piece("maybe", high - low) if top > 0 else ""
    return f'<div class="bar" aria-hidden="true">{inside}</div>'


def range_key(pairs) -> str:
    """Says what the stripes mean, only if there are any."""
    if all(low == high for low, high in pairs):
        return ""
    return ('<div class="key"><i class="maybe"></i><small>Striped: you gave a range, so the '
            "amount is somewhere in this part.</small></div>")


def own_and_owe(pic: Picture) -> str:
    top = max(pic.own[1], pic.owe[1])
    out = ""
    for name, pair, kind in (("We own", pic.own, ""), ("We owe", pic.owe, " owed")):
        text = between(*pair) if pair[1] else "Nothing added yet"
        out += (f'<div class="saverow{kind}"><div class="pair"><span>{name}</span><b>{text}</b></div>'
                f"{bar(*pair, top)}</div>")
    return out + range_key((pic.own, pic.owe))


def percent(low: float, high: float) -> str:
    low, high = f"{low:.0%}", f"{high:.0%}"
    return (low if low == high else f"{low} to {high}") if high != "0%" else "Less than 1%"


def places(parts: list[tuple[str, float, float]]) -> str:
    """Each place where the money sits. The largest one fills the line."""
    top = max((high for _, _, high in parts), default=0)
    return "".join(
        f'<div class="saverow"><div class="pair"><span>{escape(name)}</span>'
        f"<b>{between(low, high)}</b></div>{bar(low, high, top)}"
        f"<small>{percent(*share(parts, i))} of what you own</small></div>"
        for i, (name, low, high) in enumerate(parts)) + range_key([p[1:] for p in parts])


def months(value: float) -> str:
    """One cell for each month: six at least, twelve at most."""
    count = min(max(math.ceil(value), 6), MOST_CELLS)
    cells = "".join(f'<i style="--f:{min(max(value - n, 0), 1):.0%}"></i>' for n in range(count))
    return f'<div class="cells" aria-hidden="true">{cells}</div>'


def months_text(value: float) -> str:
    return ("Your bank and cash money covers less than one month of your usual needs." if value < 1
            else f"Your bank and cash money covers about {value:.1f} months of your usual needs.")


def next_date(d: Dated) -> str:
    return (f'<div class="next"><div class="cal"><span>{d.day:%b}</span><b>{d.day.day}</b>'
            f"<small>{d.day.year}</small></div>"
            f'<div class="mid">{escape(d.name)} {d.words}</div></div>')


def year_line(coming: list[Dated], today: date) -> str:
    """The next twelve months on one line. The rows below it say the same in words."""
    near = [d for d in coming if d.left <= YEAR]
    if not near:
        return ""
    marks = "".join(f'<i class="mark {d.side}" style="--at:{d.left / YEAR:.1%}"></i>' for d in near)
    names = "".join(f'<small style="--at:{n * 25}%">'
                    f"{'Today' if not n else f'{today + timedelta(days=YEAR * n // 4):%b}'}</small>"
                    for n in range(5))
    return f'<div class="year" aria-hidden="true">{marks}{names}</div>'


def date_rows(items: list[Dated]) -> str:
    return "".join(
        f'<div class="dated"><i class="mark {d.side}"></i><div><b>{escape(d.name)}</b> {d.words}'
        f"<small>{d.day.day} {d.day:%b %Y} · {escape(d.kind)} · {range_text(d.low, d.high)}</small>"
        "</div></div>" for d in items)
