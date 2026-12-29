"""The drawn parts of the Deals page. Each function returns HTML, with all text escaped."""
import re
from html import escape

from core.deals import Match
from core.ledger import rupees
from ui import parts, signals

# our own badges, not the companies' logos: a short name on a color that people connect with it
BRANDS = {"jio-year": ("Jio", "#1d4ed8"), "jiohotstar-year": ("JH", "#6d28d9"),
          "prime-year": ("prime", "#0369a1"), "swiggy-one": ("S", "#c2410c"),
          "uber-one": ("Uber", "#3f3f46"), "jan-aushadhi": ("JA", "#0f766e")}


def badge(key: str) -> str:
    word, color = BRANDS.get(key, ("₹", "#08763a"))
    size = {1: 24, 2: 19, 3: 17, 4: 14}.get(len(word), 12)
    return parts.picture(
        f'<svg viewBox="0 0 44 44"><rect width="44" height="44" rx="13" fill="{color}"/>'
        f'<text x="22" y="23" fill="#fff" font-family="Arial,sans-serif" font-weight="700" '
        f'font-size="{size}" text-anchor="middle" dominant-baseline="central">{escape(word)}</text>'
        "</svg>", 'width="44" height="44"')


def _url(key: str) -> str:
    return re.search(r'src="([^"]+)"', badge(key))[1]


CSS = """
.dealbars{display:grid;gap:12px;margin-block:16px 12px}
.dealbars .pair{font-size:.9375rem;color:var(--muted)}
.dealbars .pair b{font-size:1.125rem;color:var(--ink)}
.dealbar{display:flex;gap:3px;block-size:18px;margin-block-start:4px}
.dealbar i{flex:none;min-inline-size:4px;border-radius:6px;background:var(--faint)}
/* one line for each deal: the tag, the name and what is less, then both prices */
[class*="st-key-row-deal-"] summary{min-block-size:72px;align-items:center}
[class*="st-key-row-deal-"] summary [data-testid=stMarkdownContainer]{flex:1;inline-size:100%}
[class*="st-key-row-deal-"] summary p{display:grid;grid-template-columns:44px minmax(0,1fr) auto;column-gap:12px;
  align-items:center;line-height:1.35}
[class*="st-key-row-deal-"] summary p::before{content:"";grid-row:1/3;inline-size:44px;block-size:44px;
  background:center/contain no-repeat}
BADGES
[class*="st-key-row-deal-"] summary strong{font-weight:650;overflow-wrap:anywhere}
[class*="st-key-row-deal-"] summary em{grid-row:1/3;grid-column:3;font-style:normal;font-size:1rem;font-weight:700;
  padding:5px 10px;border-radius:9px;background:#08763a;color:#fff;font-variant-numeric:tabular-nums;white-space:nowrap}
[class*="st-key-row-deal-"] summary small,[class*="st-key-row-deal-"] summary p>span{grid-column:2;font-size:1.0625rem;
  font-weight:650;color:var(--ink)!important;font-variant-numeric:tabular-nums}
[class*="st-key-row-deal-"] summary del{font-size:.9375rem;font-weight:500;color:var(--muted)}
[class*="st-key-row-deal-"] .points li{font-size:1rem}
/* a deal that does not pay for sure has no paper of its own, and no color if it costs money */
[class*="st-key-quiet-deal-"]{padding-block:8px 12px;gap:8px!important}
[class*="st-key-quiet-deal-"]~[class*="st-key-quiet-deal-"]{border-block-start:1px solid var(--line);padding-block-start:20px}
.dealoff .dealtop img{filter:grayscale(1);opacity:.6}
.dealquiet{font-size:1.0625rem;font-weight:600;line-height:1.35;margin-block-start:6px}
.dealorders{display:flex;flex-wrap:wrap;gap:5px;margin-block:16px 6px}
.dealorders i{inline-size:16px;block-size:20px;border-radius:4px;background:var(--faint)}
.dealfact{margin:8px 0 0!important;line-height:1.4}
[class*="st-key-pane-deal-"] .dealtop+.mid,[class*="st-key-quiet-deal-"] .dealtop+.mid{margin-block-start:8px}
[class*="st-key-pane-deal-"] .points li,[class*="st-key-quiet-deal-"] .points li{font-size:1rem}
[class*="st-key-pane-deal-"] small{line-height:1.4}
/* the total is one large price tag, the only colored card in the app */
.st-key-pane-deal-total{margin-block-start:12px;background:#08763a!important;border-color:#08763a!important;
  position:relative;padding-inline-start:52px!important}
.st-key-pane-deal-total::before{content:"";position:absolute;inset-inline-start:20px;inset-block-start:calc(50% - 8px);
  inline-size:16px;block-size:16px;border-radius:50%;background:var(--notch)}
.st-key-pane-deal-total .sig-top img{display:none}
.st-key-pane-deal-total :is(.sig-kind,.sig-line,.sig-note){color:#fff!important}
.dealtop{display:flex;align-items:center;gap:12px;font-weight:650}
.dealtop img{flex:none;inline-size:44px;block-size:44px}
.st-key-pane-deal-teaser{position:relative;padding:14px 16px!important}
/* a tap anywhere on the card is a tap on its button */
.st-key-pane-deal-teaser .stElementContainer,.st-key-pane-deal-teaser .stButton,.st-key-pane-deal-teaser button{position:static}
.st-key-pane-deal-teaser button::after{content:"";position:absolute;inset:0;border-radius:28px}
.dealtease-top{display:flex;align-items:center;gap:12px}
.dealtease-top>img{flex:none;inline-size:40px;block-size:40px}
.dealtease{font-size:1.125rem;font-weight:650;line-height:1.25;letter-spacing:-.01em;margin-block-end:2px}
.dealtease.plain{font-size:1rem}
.dealtease b{font-size:1.75rem;font-weight:700;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.dealtease+small{display:block;margin-block-start:2px;line-height:1.4}
""".replace("BADGES", "\n".join(
    f'.st-key-row-deal-{key} summary p::before{{background-image:url("{_url(key)}")}}'
    for key in BRANDS))


def count_on_tab(number: int) -> str:
    """A small count on the Deals tab, so a family sees from any page that a deal waits."""
    if not number:
        return "<style></style>"
    return ("<style>.st-key-page button:last-of-type{position:relative}"
            f'.st-key-page button:last-of-type::after{{content:"{number}";position:absolute;'
            "inset-block-start:4px;inset-inline-start:calc(50% + 7px);min-inline-size:18px;block-size:18px;"
            "border-radius:9px;background:#08763a;color:#fff;font-size:.75rem;font-weight:700;"
            "line-height:18px;text-align:center}</style>")


def bars(m: Match) -> str:
    """Two bars on one scale that starts at zero: the fee, and what comes back."""
    top = max(value for _, value in m.bars)
    out = "".join(
        f'<div><div class="pair"><span>{escape(label)}</span><b>{rupees(value)}</b></div>'
        f'<div class="dealbar" aria-hidden="true"><i style="inline-size:{value / top * 100:.1f}%">'
        "</i></div></div>" for label, value in m.bars)
    return f'<div class="dealbars">{out}</div>'


def row(m: Match) -> str:
    """The label of one yearly deal, in Markdown: name, what is less, both prices."""
    (_, old), (_, new) = m.bars
    return (f"**{m.deal.name.split(',')[0]}** *{rupees(m.yearly)} less* "
            f":small[~~{rupees(old)}~~ {rupees(new)}]")


def head(m: Match) -> str:
    """The offer, a visual and one or two facts."""
    top = f'<div class="dealtop">{badge(m.deal.key)}<span>{escape(m.deal.name)}</span></div>'
    title = f'<div class="mid">{escape(m.headline)}</div>'
    if m.verdict == "costs":
        return (f'<div class="dealoff">{top}<div class="dealquiet">{escape(m.headline)}</div>'
                f"{line(m.facts[-1])}</div>")
    if m.verdict == "info":                # a warning about medicine is never behind a tap
        return top + title + "".join(line(x) for x in [*m.facts, *m.deal.fine_print])
    if m.bars:
        return top + title + bars(m) + line(m.facts[-1])
    return (f'{top}{title}<div class="dealorders" aria-hidden="true">{"<i></i>" * m.orders}</div>'
            f"<small>{escape(m.facts[0])}</small>{line(m.facts[-1])}")


def line(text: str) -> str:
    return f'<p class="dealfact">{escape(text)}</p>'


def more(m: Match) -> str:
    """The sums and the fine print that the head leaves out. Empty if it leaves out nothing."""
    rest = [] if m.verdict == "info" else [*m.facts[1 if m.orders else 0:-1], *m.deal.fine_print]
    return parts.points(rest) if rest else ""


def to_confirm(found: list[Match]) -> str:
    """Some prices come from a page that is not official, so the family must check them."""
    if all(m.deal.official for m in found):
        return ""
    return f"{'Price' if len(found) == 1 else 'Prices'} to confirm before you pay."


def count(found: list[Match]) -> str:
    return (f"{len(found)} {'deal matches' if len(found) == 1 else 'deals match'} "
            "what you already pay.")


def total(found: list[Match]) -> str:
    """The answer to the question at the top of the page."""
    yearly = [m for m in found if m.yearly]
    return (signals.signal("deal", "", sum(m.yearly for m in yearly), "less in a year",
                           to_confirm(yearly), f"{len(yearly)} {'deal' if len(yearly) == 1 else 'deals'}"))


def teaser(found: list[Match]) -> str:
    """found: the deals that can help, the surest saving first."""
    plain = ""
    if yearly := [m for m in found if m.yearly]:
        first = f"Pay <b>{rupees(sum(m.yearly for m in yearly))}</b> less a year"
        note = f"{count(yearly)} {to_confirm(yearly)}"
    else:
        m = found[0]
        first, plain = escape(m.headline), " plain"
        note = f"{m.deal.name}. " + (to_confirm([m]) or m.deal.fine_print[0])
    return (f'<div class="dealtease-top">{signals.TAG}<div><div class="dealtease{plain}">{first}</div>'
            f"<small>{escape(note.strip())}</small></div></div>")
