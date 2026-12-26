"""The drawn parts of the Deals page. Each function returns HTML, with all text escaped."""
from html import escape

from core.deals import Match
from core.ledger import rupees
from ui import parts

CSS = """
.dealgroup{font-size:1.125rem;font-weight:650;line-height:1.3;padding-block:12px 0}
.dealbars{display:grid;gap:12px;margin-block:16px 12px}
.dealbars .pair{font-size:.9375rem;color:var(--muted)}
.dealbars .pair b{font-size:1.125rem;color:var(--ink)}
.dealbar{display:flex;gap:3px;block-size:18px;margin-block-start:4px}
.dealbar i{flex:none;min-inline-size:4px;border-radius:6px;background:var(--faint)}
.dealbar i.good{background:var(--good)}
.dealbar u{flex:1;border:1.5px dashed var(--faint);border-radius:6px}
.dealorders{display:flex;flex-wrap:wrap;gap:5px;margin-block:16px 6px}
.dealorders i{inline-size:16px;block-size:20px;border-radius:4px;background:var(--faint)}
.dealfact{margin:8px 0 0!important;line-height:1.4}
.dealmore{margin-block-end:-12px}
.dealmore summary{display:flex;align-items:center;min-block-size:48px;cursor:pointer;font-size:.9375rem;
  font-weight:600;color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.dealmore .points{margin:0!important}
.dealmore .points li,[class*="st-key-pane-deal-"] .points li{font-size:1rem}
[class*="st-key-pane-deal-"] small{line-height:1.4}
.st-key-pane-deal-total{margin-block-start:12px}
.st-key-pane-deal-teaser{position:relative;padding:14px 16px!important}
/* a tap anywhere on the card is a tap on its button */
.st-key-pane-deal-teaser .stElementContainer,.st-key-pane-deal-teaser .stButton,.st-key-pane-deal-teaser button{position:static}
.st-key-pane-deal-teaser button::after{content:"";position:absolute;inset:0;border-radius:28px}
.dealtease{font-size:1.125rem;font-weight:650;line-height:1.25;letter-spacing:-.01em;margin-block-end:2px}
.dealtease.plain{font-size:1rem}
.dealtease b{font-size:1.75rem;font-weight:700;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.dealtease+small{display:block;line-height:1.4}
"""


def group(label: str) -> str:
    return f'<div class="dealgroup" role="heading" aria-level="3">{escape(label)}</div>'


def bars(m: Match) -> str:
    """Two bars on one scale that starts at zero. The dashed part is what the family keeps."""
    top = max(value for _, value in m.bars)
    out = ""
    for i, (label, value) in enumerate(m.bars):
        saves = m.verdict == "saves" and i == 1
        out += (f'<div><div class="pair"><span>{escape(label)}</span><b>{rupees(value)}</b></div>'
                f'<div class="dealbar" aria-hidden="true"><i class="{"good" if saves else ""}" '
                f'style="inline-size:{value / top * 100:.1f}%"></i>{"<u></u>" if saves else ""}'
                "</div></div>")
    return f'<div class="dealbars">{out}</div>'


def head(m: Match, fine_print: bool = True) -> str:
    """Headline, visual and one or two facts. The rest is one tap away, but not for medicine."""
    if m.verdict == "info":
        visual, facts, more = "", [*m.facts, *m.deal.fine_print], []
    elif m.bars:                           # the bars already show the numbers of the other facts
        visual, facts, more = bars(m), m.facts[-1:], m.facts[:-1]
    else:
        visual = (f'<div class="dealorders" aria-hidden="true">{"<i></i>" * m.orders}</div>'
                  f"<small>{escape(m.facts[0])}</small>")
        facts, more = m.facts[1:], []
    if fine_print and m.verdict != "info":
        more = [*more, *m.deal.fine_print]
    out = (f'<small>{escape(m.deal.name)}</small><div class="mid">{escape(m.headline)}</div>{visual}'
           + "".join(f'<p class="dealfact">{escape(x)}</p>' for x in facts))
    if more:
        out += ('<details class="dealmore"><summary>More about this deal</summary>'
                f"{parts.points(more)}</details>")
    return out


def to_confirm(found: list[Match]) -> str:
    """Some prices come from a page that is not official, so the family must check them."""
    if all(m.deal.official for m in found):
        return ""
    return f"{'Price' if len(found) == 1 else 'Prices'} to confirm before you pay."


def count(found: list[Match]) -> str:
    return (f"{len(found)} {'deal matches' if len(found) == 1 else 'deals match'} "
            "what you already pay.")


def total(found: list[Match]) -> str:
    yearly = [m for m in found if m.yearly]
    return (f"<small>Less to pay in a year, if you take them</small>"
            f"{parts.amount(sum(m.yearly for m in yearly))}"
            f'<p class="dealfact">{count(yearly)} {to_confirm(yearly)}</p>'
            "<small>This is not a saving until you set it aside.</small>")


def teaser(found: list[Match]) -> str:
    """found: the deals that can help, the surest saving first."""
    plain = ""
    if yearly := [m for m in found if m.yearly]:
        line = f"Pay <b>{rupees(sum(m.yearly for m in yearly))}</b> less a year"
        note = f"{count(yearly)} {to_confirm(yearly)}"
    else:
        m = found[0]
        line, plain = escape(m.headline), " plain"
        note = f"{m.deal.name}. " + (to_confirm([m]) or m.deal.fine_print[0])
    return f'<div class="dealtease{plain}">{line}</div><small>{escape(note.strip())}</small>'
