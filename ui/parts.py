"""The drawn parts of the design: amounts, ticks, ticket, calendar cards and coins.

Each function returns HTML. All user text goes through html.escape.
The CSS uses only the variables in ui/theme.py, so it works in light and dark.
"""
import base64
import math
from datetime import date
from html import escape

from core.ledger import rupees

CSS = """
.amount{font-size:clamp(2.75rem,2rem + 4vw,3.75rem);font-weight:700;line-height:1;letter-spacing:-.04em;
  font-variant-numeric:tabular-nums;color:var(--ink)}
.amount i,.mid i{font-style:normal;color:var(--faint)}
.mid{font-size:1.5rem;font-weight:650;letter-spacing:-.02em;line-height:1.2;font-variant-numeric:tabular-nums}
.promise{font-size:clamp(1.75rem,1.4rem + 2vw,2.25rem);font-weight:650;line-height:1.15;letter-spacing:-.03em;
  margin:0;color:var(--faint);text-wrap:balance}
.promise b{color:var(--ink);font-weight:650}
.promise img{inline-size:1.05em;block-size:1.05em;vertical-align:-.17em}
.split{display:flex;justify-content:space-between;align-items:flex-end;gap:16px}
.facts{display:grid;min-inline-size:8.5rem}
.facts{flex:none}.facts div{display:flex;justify-content:space-between;gap:14px;padding-block:5px;font-size:.9375rem;color:var(--muted)}
.facts div+div{border-block-start:1px solid var(--line)}
.facts b{color:var(--ink);font-variant-numeric:tabular-nums;white-space:nowrap}
.ticks{display:flex;gap:3px;block-size:26px;margin-block:14px 6px}
.ticks.small{block-size:12px;margin-block:8px 4px}
.ticks i{flex:1;border-radius:2px;background:var(--off)}
.ticks i.on{background:var(--good)}
.ends{display:flex;justify-content:space-between;gap:12px;font-size:.9375rem;color:var(--muted)}
.tear{position:relative;block-size:0;border-block-start:2px dashed var(--line);margin:14px 0 16px}
.tear::before,.tear::after{content:"";position:absolute;inset-block-start:-13px;inline-size:24px;block-size:24px;
  border-radius:50%;background:var(--notch)}
.tear::before{inset-inline-start:-34px}.tear::after{inset-inline-end:-34px}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding-block:10px 6px}
.cal{position:relative;border-radius:18px;background:linear-gradient(180deg,var(--pane) 40%,var(--calfoot));
  box-shadow:inset 0 -5px 0 var(--caledge),0 6px 14px var(--shade);text-align:center;padding-block-end:15px}
.cal::before,.cal::after{content:"";position:absolute;inset-block-start:-7px;inline-size:7px;block-size:17px;border-radius:7px;
  background:linear-gradient(90deg,#c9c9cd,#fff 45%,#b4b4b9);box-shadow:0 1px 2px rgba(0,0,0,.25)}
.cal::before{inset-inline-start:20%}.cal::after{inset-inline-end:20%}
.cal span{display:block;border-radius:18px 18px 0 0;background:linear-gradient(180deg,#ff9189,#f3685f);color:#4a0f0b;
  font-size:.9375rem;font-weight:650;padding:9px 2px 6px}
.cal b{display:block;font-size:1.125rem;font-weight:700;letter-spacing:-.02em;padding:12px 2px 0;font-variant-numeric:tabular-nums}
.cal small{display:block;padding-inline:6px;overflow-wrap:anywhere;line-height:1.25}
.coins{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:6px;align-items:end;text-align:center}
.coins div{display:grid;justify-items:center;gap:6px}
.coins img{inline-size:min(100%,58px);block-size:auto;overflow:visible}
.coins b{font-size:1rem;font-weight:650;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.coins small{white-space:nowrap}.coins .now small{color:var(--ink)!important;font-weight:650}
@media (max-width:360px){.coins b{font-size:.875rem}}
.points{list-style:none!important;margin:14px 0 0!important;padding:0!important}
.points li{padding:10px 0;border-block-start:1px solid var(--line);line-height:1.4;margin:0!important;font-size:1.125rem}
.done{display:grid;justify-items:center;text-align:center;gap:4px;padding-block:10px}
.badge{position:relative;font-size:3.5rem;line-height:1.1}
.badge img{position:absolute;inset-block-end:0;inset-inline-end:-12px;inline-size:28px;block-size:28px}
@media (prefers-reduced-motion:no-preference){
  .badge{animation:land .24s cubic-bezier(.22,1,.36,1)}@keyframes land{from{transform:translateY(-10px);opacity:0}}
  .ticks i.on{animation:fill .24s calc(var(--n)*8ms) cubic-bezier(.22,1,.36,1) backwards}@keyframes fill{from{transform:scaleY(.2)}}}
"""

def picture(svg: str, size: str) -> str:
    """Streamlit removes inline SVG from HTML, so each drawing is an image."""
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = base64.b64encode(svg.encode()).decode()
    return f'<img alt="" {size} src="data:image/svg+xml;base64,{data}">'


COIN = picture('<svg viewBox="0 0 40 40"><circle cx="20" cy="21.500" r="18" fill="#b87408"/>'
        '<circle cx="20" cy="19" r="18" fill="#f7bd31"/><circle cx="20" cy="19" r="14" fill="none" '
        'stroke="#d8930f" stroke-width="2"/><path d="M14 11h12M14 16h12M14 11h4c7 0 7 9.500 0 9.500h-4l8.500 8" '
        'fill="none" stroke="#8a5303" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/></svg>', 'width="40" height="40"')
TICK = picture('<svg viewBox="0 0 28 28"><circle cx="14" cy="14" r="14" fill="#fff"/>'
        '<circle cx="14" cy="14" r="11.500" fill="#0b8a3e"/><path d="M9 14.500l3.500 3.500L19.500 11" fill="none" '
        'stroke="#fff" stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round"/></svg>',
               'width="28" height="28"')


def amount(value: float, size: str = "amount") -> str:
    """The rupee sign steps back, so the number is what the eye finds first."""
    return f'<div class="{size}">{rupees(value).replace("₹", "<i>₹</i>")}</div>'


def ticks(share: float, small: bool = False) -> str:
    """A level made of short lines. The text next to it must say the same thing."""
    count = 40
    on = round(min(max(share, 0), 1) * count)
    if share > 0:
        on = max(on, 1)
    lines = "".join(f'<i class="on" style="--n:{i}"></i>' if i < on else "<i></i>"
                    for i in range(count))
    return f'<div class="ticks{" small" if small else ""}" aria-hidden="true">{lines}</div>'


def ends(left: str, right: str) -> str:
    return f'<div class="ends"><span>{escape(left)}</span><span>{escape(right)}</span></div>'


def facts(pairs: list[tuple[str, float]]) -> str:
    return '<div class="facts">' + "".join(
        f"<div><span>{escape(k)}</span><b>{rupees(v)}</b></div>" for k, v in pairs) + "</div>"


def calendar_cards(items: list[dict]) -> str:
    return '<div class="cards">' + "".join(
        f'<div class="cal"><span>{x["day"]:%d %b}</span><b>{rupees(x["amount"])}</b>'
        f"<small>{escape(x['name'])}</small></div>" for x in items) + "</div>"


def coin_stack(coins: int, gold: bool) -> str:
    """One stack, drawn from the bottom coin to the top one."""
    face, side, edge, mark = (("#f7c23c", "#d48f12", "#9c6206", "#a96c08") if gold else
                              ("#eeeeef", "#b4b4b9", "#808086", "#98989d"))
    step, top = 7, 12
    height = top * 2 + step * max(coins, 1) + 2
    out = ""
    for i in range(coins):
        y = height - 2 - top - step * (i + 1)
        out += (f'<path d="M2 {y}v{step}a28 {top - 3} 0 0 0 56 0v-{step}" fill="{side}" '
                f'stroke="{edge}" stroke-width=".8"/>')
        out += "".join(f'<path d="M{x} {y + 9 - abs(x - 30) * .13:.1f}v{step - 2}" stroke="{edge}" '
                       'stroke-width=".7" opacity=".55"/>' for x in range(7, 56, 4))
        out += (f'<ellipse cx="30" cy="{y}" rx="28" ry="{top - 3}" fill="{face}" stroke="{edge}" '
                'stroke-width=".8"/>')
    if coins:
        y = height - 2 - top - step * coins
        out += (f'<ellipse cx="30" cy="{y}" rx="22" ry="6.500" fill="none" stroke="{mark}"/>'
                f'<path d="M25 {y - 3}h10M25 {y}h10M25 {y - 3}h3c6 0 6 4.500 0 4.500h-3l7 2.800" '
                f'fill="none" stroke="{mark}" stroke-width="1.300"/>')
    else:
        out = (f'<ellipse cx="30" cy="{height - top}" rx="28" ry="9" fill="none" stroke="{edge}" '
               'stroke-dasharray="4 4"/>')
    return picture(f'<svg viewBox="0 0 60 {height}">{out}</svg>',
                   f'width="60" height="{height}"')


def coins(weeks: list[tuple[str, float]]) -> str:
    """One stack for each week. The last one is gold. All use the same scale.

    The gold label is not green: a tall stack is not good news."""
    top = max((v for _, v in weeks), default=0)
    out = ""
    for i, (label, value) in enumerate(weeks):
        now = i == len(weeks) - 1
        number = math.ceil(value / top * 14) if top and value > 0 else 0
        out += (f'<div class="{"now" if now else ""}"><b>{rupees(round(value))}</b>'
                f"{coin_stack(number, now)}<small>{escape(label)}</small></div>")
    return f'<div class="coins">{out}</div>'


def points(lines: list[str]) -> str:
    return '<ul class="points">' + "".join(f"<li>{escape(x)}</li>" for x in lines) + "</ul>"


def saved(icon: str, title: str, note: str) -> str:
    return (f'<div class="done"><div class="badge">{icon}{TICK}</div>'
            f'<div class="mid">{escape(title)}</div><small>{escape(note)}</small></div>')


def day_label(day: date, today: date, logged: set[str]) -> str:
    """A check for a logged day, a dot for any other day. Never a cross."""
    mark = "✓" if day.isoformat() in logged else "•"
    return f"{day:%a} **{day.day}** :small[{mark}]"
