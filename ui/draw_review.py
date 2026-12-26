"""The drawn parts of the review. Each function returns HTML, with all text escaped."""
from core import speech
from core.ledger import rupees
from ui import parts
from ui.parts import escape

CSS = """
.say-head{display:flex;align-items:baseline;gap:10px;font-size:1.125rem;font-weight:650;line-height:1.3}
.say-head>span{flex:1;min-inline-size:0;overflow-wrap:anywhere}
.say-head b{font-size:1.25rem;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.say-n{flex:none;display:grid;place-items:center;inline-size:1.75rem;block-size:1.75rem;border-radius:50%;
  border:1.5px solid var(--faint);font-size:.9375rem;font-style:normal;font-weight:650;line-height:1}
.say-bars{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:8px 12px;align-items:center;
  margin-block:14px 10px;font-size:.9375rem;color:var(--muted)}
.say-bars i{display:block;block-size:14px;min-inline-size:3px;border-radius:4px;background:var(--faint)}
.say-bars i.now{background:var(--ink)}
.say-bars b{color:var(--ink);font-weight:650;font-variant-numeric:tabular-nums;text-align:end}
.say-marks{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-block:12px 8px}
.say-marks i{inline-size:14px;block-size:14px;border-radius:50%;border:2px solid var(--faint)}
.say-marks i.on{background:var(--ink);border-color:var(--ink)}
.say-marks span{font-size:.9375rem;color:var(--muted)}
.say-note{margin:0!important;font-size:.9375rem;line-height:1.45;color:var(--muted)}
"""


def head(title: str, number: int | None = None, amount: float | None = None) -> str:
    """The number is the place of this card in what the voice says."""
    first = f'<i class="say-n">{number}</i>' if number else ""
    last = f"<b>{rupees(amount)}</b>" if amount is not None else ""
    return f'<div class="say-head">{first}<span>{escape(title)}</span>{last}</div>'


def note(text: str) -> str:
    return f'<p class="say-note">{escape(text)}</p>'


def bars(rows: list[tuple[str, float]], top: float) -> str:
    """Level bars on one scale. The first one is the week in the review."""
    out = ""
    for i, (label, value) in enumerate(rows):
        share = min(value / top, 1) * 100 if top else 0
        out += (f'<span>{escape(label)}</span><div aria-hidden="true">'
                f'<i class="{"" if i else "now"}" style="inline-size:{share:.1f}%"></i></div>'
                f"<b>{rupees(value)}</b>")
    return f'<div class="say-bars">{out}</div>'


def marks(on: int, total: int, text: str = "") -> str:
    """One mark for each time or day. Without text, the words next to it give the count."""
    dots = '<i class="on"></i>' * on + "<i></i>" * (total - on)
    words = f"<span>{escape(text)}</span>" if text else ""
    return f'<div class="say-marks">{dots}{words}</div>'


def win(facts: dict, number: int | None = None, goal: tuple[float, float] | None = None) -> str:
    """goal: what is set aside so far, and the amount that the family needs."""
    out = head(speech.win_text(facts), number)
    if facts["kind"] == "down":
        return out + bars([("This week", facts["now"]), ("Usual", facts["usual"])], facts["usual"])
    if facts["kind"] == "days":
        return out + marks(facts["days"], 7)
    if goal and goal[1] > 0:
        return out + parts.ticks(goal[0] / goal[1]) + parts.ends(
            f"Set aside so far: {rupees(round(goal[0]))}", f"Goal: {rupees(round(goal[1]))}")
    return out


def last_step(result: dict, number: int | None = None) -> str:
    title = {"lower": "Your step worked", "same": "Your last step"}.get(result["status"])
    if not title:                       # too few days: an amount here would mislead
        return head("Your last step", number) + note(speech.last_step_text(result))
    before, after = result["before"], result["after"]
    # the title already says the first sentence
    text = speech.last_step_text(result).removeprefix(f"{title}. ")
    return (head(title, number) + bars([("After", after), ("Before", before)], max(before, after))
            + note(text))


def leak(x: dict, top: float, number: int | None = None) -> str:
    """top: the largest amount of all leaks, so that the cards can be compared."""
    rows = [("This week", x["week"])]
    if x["usual"] is not None:
        rows.append(("Usual", x["usual"]))
    out = head(x["group"], number, x["amount"]) + bars(rows, top)
    if x["reason"] == "repeat":
        out += marks(x["orders"], x["orders"])
    out += note(speech.leak_text(x))
    if x["usual"] is None:
        out += note("No usual yet. It needs two earlier weeks.")
    return out


def step(orders: int) -> str:
    """One time less than this week."""
    left = f"{orders - 1}" if orders > 1 else "none"
    return marks(orders - 1, orders, f"{orders} this week, {left} next week")
