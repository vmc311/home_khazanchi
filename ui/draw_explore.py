"""The pictures of Explore: columns for time, bars for names. All text is escaped.

One ink for the bar that matters and one grey for the rest, because color belongs to objects.
Every value is also in words, so nobody has to guess a height."""
from core.explore import Answer, Row
from core.ledger import rupees
from ui.parts import escape

MOST_LABELS = 7          # more columns than this get one label, and the rest is in the list below
CSS = """<style>
.st-key-pane-explore{gap:14px!important}
.st-key-explore-bar [data-testid=stHorizontalBlock],[class*="st-key-explore-inside"] [data-testid=stHorizontalBlock]{flex-wrap:nowrap;gap:12px}
.st-key-explore-bar [data-testid=stColumn],[class*="st-key-explore-inside"] [data-testid=stColumn]{min-inline-size:0}
.st-key-explore-bar [data-testid=stHorizontalBlock]{gap:8px}
.st-key-explore-bar [data-testid=stHorizontalBlock]>[data-testid=stColumn]:last-child{flex:0 0 48px!important}
/* the filter is a round button here, and its name stays for screen readers */
.st-key-explore-filter button{inline-size:48px;min-inline-size:48px;block-size:48px;min-block-size:48px;padding:0!important;border-radius:50%!important;justify-content:center}
.st-key-explore-filter button p{position:absolute;inline-size:1px;block-size:1px;overflow:hidden;clip-path:inset(50%)}
.st-key-explore-filter button [data-testid=stIconMaterial]:not(:first-child),.st-key-explore-filter button>div>:last-child:not(:first-child){display:none}
.st-key-explore-more{justify-content:space-between;gap:0 12px!important}
.st-key-explore-more>*{flex:none!important;inline-size:auto!important}
.st-key-explore-more>:first-child:not(:last-child){flex:1 1 0!important;min-inline-size:0}
/* one line that slides on a phone, so that the answer stays in sight */
.st-key-explore-examples{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;gap:8px!important;
  inline-size:calc(100% + 40px)!important;max-inline-size:none!important;margin:-4px -20px;padding:4px 20px}
.st-key-explore-examples>*{flex:none!important;inline-size:auto!important}
.st-key-explore-examples button{white-space:nowrap;box-shadow:none;border-color:var(--line)}
.st-key-explore-examples button p{font-size:.9375rem;font-weight:500}
@media (min-width:40em){.st-key-explore-examples{flex-wrap:wrap!important}}
.ex-line{font-size:1.25rem;font-weight:600;line-height:1.35;letter-spacing:-.01em;overflow-wrap:anywhere}
.ex-line b{font-size:2rem;font-weight:700;line-height:1.15;letter-spacing:-.03em;white-space:nowrap}
.ex-dates{margin:4px 0 0!important;font-size:.9375rem;color:var(--muted)}
.ex-key{display:flex;flex-wrap:wrap;gap:4px 16px;margin-block-end:12px;font-size:.9375rem}
.ex-key span{display:flex;align-items:center;gap:8px}
.ex-key i{flex:none;inline-size:12px;block-size:12px;border-radius:3px}
.ex-a{background:var(--ink)}.ex-b{background:var(--faint)}
.ex-bars{display:grid;gap:14px}
.ex-bars .top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;line-height:1.35}
.ex-bars .top span{min-inline-size:0;overflow-wrap:anywhere}
.ex-bars b{font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap}
.ex-bars .ex-pair{display:flex;align-items:center;gap:10px;margin-block-start:4px}
.ex-bars .ex-pair i,.ex-bars>div>i{display:block;block-size:12px;min-inline-size:2px;border-radius:0 4px 4px 0;margin-block-start:4px}
.ex-bars .ex-pair i{margin:0}
.ex-bars .ex-pair div{flex:1;min-inline-size:0}
.ex-bars .ex-pair b{flex:none;min-inline-size:4.75rem;text-align:end;font-size:.9375rem}
.ex-cols{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:0;margin-block-start:4px}
.ex-cols>div{display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:auto 1fr auto;min-inline-size:0;text-align:center}
.ex-cols .cap{block-size:1.5rem;font-size:.9375rem;font-weight:650;line-height:1.5rem;white-space:nowrap;
  display:flex;justify-content:center;font-variant-numeric:tabular-nums}
.ex-cols>.at-start .cap,.ex-cols>.at-start small{justify-content:flex-start}
.ex-cols>.at-end .cap,.ex-cols>.at-end small{justify-content:flex-end}
.ex-cols .well{block-size:132px;display:flex;align-items:flex-end;justify-content:center;gap:2px;border-block-end:1px solid var(--line)}
.ex-cols .well i{flex:0 1 24px;min-inline-size:2px;margin-inline:1px;border-radius:4px 4px 0 0}
.ex-cols .cut i{-webkit-mask-image:repeating-linear-gradient(135deg,#000 0 3px,rgba(0,0,0,.3) 3px 6px);
  mask-image:repeating-linear-gradient(135deg,#000 0 3px,rgba(0,0,0,.3) 3px 6px)}
.ex-cols small{block-size:1.75rem;display:flex;justify-content:center;align-items:center;white-space:nowrap;line-height:1}
.ex-cols.few small{white-space:normal;block-size:auto;min-block-size:1.75rem;padding:6px 3px 0;line-height:1.2;align-items:flex-start}
@media (max-width:365px){.ex-cols.few small{padding-inline:10px}}
.ex-list{display:grid;font-size:.9375rem}
.ex-list>div{display:flex;justify-content:space-between;gap:12px;padding-block:8px}
.ex-list>div+div{border-block-start:1px solid var(--line)}
.ex-list span{min-inline-size:0;overflow-wrap:anywhere}
.ex-list small{display:block;line-height:1.4}
.ex-list b{font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap}
.ex-facts{list-style:none!important;margin:0!important;padding:0!important;display:grid;gap:6px}
.ex-facts li{margin:0!important;padding:0 0 0 14px;border-inline-start:3px solid var(--line);font-size:1rem;line-height:1.4;overflow-wrap:anywhere}
</style>"""


def short(value: float, money: bool) -> str:
    """₹45k and ₹1.2L fit above a narrow column. The full amount is in the list."""
    if not money:
        return f"{value:.0f}"
    for size, name in ((10_000_000, "Cr"), (100_000, "L"), (1000, "k")):
        if round(value) >= size:
            return f"₹{value / size:.{0 if value / size >= 10 else 1}f}".replace(".0", "") + name
    return f"₹{value:.0f}"


def full(value: float, money: bool) -> str:
    return rupees(round(value)) if money else f"{value:.0f}"


def sentence(a: Answer) -> str:
    number = f"<b>{escape(a.number)}</b>" if a.number else ""
    text = " ".join(x for x in (escape(a.before), number, escape(a.after)) if x)
    dates = f'<p class="ex-dates">{escape(a.dates)}</p>' if a.dates else ""
    return f'<div class="ex-line">{text.replace("</b> ,", "</b>,")}</div>{dates}'


def key(series: list[str]) -> str:
    return '<div class="ex-key">' + "".join(
        f'<span><i class="ex-{"ab"[i]}"></i>{escape(name)}</span>'
        for i, name in enumerate(series)) + "</div>"


def chart(a: Answer, icons: dict | None = None) -> str:
    if not a.rows:
        return ""
    top = max((max(r.values) for r in a.rows), default=0)
    if not top:
        return ""
    paired = len(a.rows[0].values) == 2
    head = key(a.series) if paired else ""
    if a.split in ("month", "week", "weekday"):
        return head + columns(a, top, paired)
    return head + bars(a, top, paired, icons or {})


def bars(a: Answer, top: float, paired: bool, icons: dict) -> str:
    """Longest first. The name and the amount stand above the bar, so long names fit."""
    out = ""
    for n, row in enumerate(a.rows):
        name = escape(f"{icons[row.label]} {row.label}" if row.label in icons else row.label)
        if paired:
            lines = "".join(
                f'<div class="ex-pair"><div><i class="ex-{"ab"[i]}" style="inline-size:{v / top * 100:.1f}%">'
                f"</i></div><b>{full(v, a.money)}</b></div>" for i, v in enumerate(row.values))
            out += f'<div><div class="top"><span>{name}</span></div>{lines}</div>'
        else:
            # side by side, the first one is what the family asked about
            best = n == 0 if a.series else row.values[0] == top and not row.label.endswith(" others")
            out += (f'<div><div class="top"><span>{name}</span><b>{full(row.values[0], a.money)}</b>'
                    f'</div><i class="ex-{"a" if best else "b"}" '
                    f'style="inline-size:{row.values[0] / top * 100:.1f}%"></i></div>')
    return f'<div class="ex-bars">{out}</div>'


def columns(a: Answer, top: float, paired: bool) -> str:
    """Time runs from left to right. A striped column holds only a part of its time."""
    count = len(a.rows)
    few = count <= MOST_LABELS and not paired
    each = 1 if count <= MOST_LABELS else -(-count // 4)
    out = ""
    for n, row in enumerate(a.rows):
        best = max(row.values) == top
        cap = short(max(row.values), a.money) if few or best else ""
        name = row.label if n % each == 0 else ""
        side = "" if count <= MOST_LABELS else " at-start" if n < count / 4 else \
            " at-end" if n >= count * 3 / 4 else ""
        tone = ("a", "b") if paired else ("a",) if best else ("b",)
        well = "".join(f'<i class="ex-{t}" style="block-size:{v / top * 100:.1f}%"></i>'
                       for t, v in zip(tone, row.values))
        tip = escape(f"{row.label}: " + ", ".join(full(v, a.money) for v in row.values))
        out += (f'<div class="{"cut" if row.partial else ""}{side}" title="{tip}">'
                f'<span class="cap">{cap}</span><span class="well">{well}</span>'
                f"<small>{escape(name)}</small></div>")
    fit = " few" if count <= MOST_LABELS else ""
    return f'<div class="ex-cols{fit}" role="img" aria-label="{escape(spoken(a))}">{out}</div>'


def spoken(a: Answer) -> str:
    return "; ".join(f"{r.label} " + " and ".join(full(v, a.money) for v in r.values)
                     for r in a.rows)


def needs_list(a: Answer) -> bool:
    """The columns leave some amounts out, or shorten them."""
    return a.split in ("month", "week", "weekday") and bool(a.rows)


def numbers(a: Answer) -> str:
    def values(row: Row) -> str:
        return " · ".join(full(v, a.money) for v in row.values)
    head = f'<div><span></span><b>{escape(" · ".join(a.series))}</b></div>' if a.series else ""
    return '<div class="ex-list">' + head + "".join(
        f"<div><span>{escape(r.label)}{' (part)' if r.partial else ''}</span><b>{values(r)}</b></div>"
        for r in a.rows) + "</div>"


def facts(lines: list[str]) -> str:
    return '<ul class="ex-facts">' + "".join(f"<li>{escape(x)}</li>" for x in lines) + "</ul>"


def entries(rows: list[tuple[str, str, str]]) -> str:
    """Name, small line and amount of each entry."""
    return '<div class="ex-list">' + "".join(
        f"<div><span>{escape(name)}<small>{escape(small)}</small></span><b>{escape(value)}</b></div>"
        for name, small, value in rows) + "</div>"
