---
version: alpha
name: Home Khazanchi
description: Quiet grey, white paper and gold coins. A calm money book for Tamil and English speaking homes.
colors:
  primary: "#2B2B2D"
  on-primary: "#FFFFFF"
  coin: "#F7BD31"
  on-coin: "#4A2B00"
  calendar: "#F3685F"
  on-calendar: "#4A0F0B"
  error: "#A3262A"
  on-error: "#FFFFFF"
  light:
    canvas-top: "#F1F1F2"
    canvas-deep: "#E3E3E5"
    surface: "#FFFFFF"
    pane: "#FCFCFC"
    glass: "rgba(252, 252, 252, 0.55)"
    on-surface: "#232325"
    on-surface-muted: "#5C5C61"
    faint: "#7C7C82"
    level: "#00B040"
    level-off: "#D3D3D6"
    good-text: "#096B32"
  dark:
    canvas-top: "#202022"
    canvas-deep: "#131314"
    surface: "#232326"
    pane: "#2A2A2D"
    glass: "rgba(50, 50, 54, 0.55)"
    on-surface: "#F4F4F5"
    on-surface-muted: "#B4B4B9"
    faint: "#8E8E94"
    level: "#2FD267"
    level-off: "#47474B"
    good-text: "#5BE08A"
typography:
  display-amount:
    fontFamily: Anek Tamil Variable
    fontSize: 3.5rem
    fontWeight: 700
    lineHeight: 1
    letterSpacing: -0.03em
    fontFeature: '"tnum" 1'
  wordmark:
    fontFamily: Anek Tamil Variable
    fontSize: 1.75rem
    fontWeight: 750
    lineHeight: 1.1
    letterSpacing: -0.02em
  heading:
    fontFamily: Anek Tamil Variable
    fontSize: 1.5rem
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: -0.01em
  body:
    fontFamily: Anek Tamil Variable
    fontSize: 1rem
    fontWeight: 450
    lineHeight: 1.5
  body-strong:
    fontFamily: Anek Tamil Variable
    fontSize: 1rem
    fontWeight: 650
    lineHeight: 1.5
  small:
    fontFamily: Anek Tamil Variable
    fontSize: 0.9375rem
    fontWeight: 500
    lineHeight: 1.45
  tamil-heading:
    fontFamily: Anek Tamil Variable
    fontSize: 1.5rem
    fontWeight: 650
    lineHeight: 1.45
    letterSpacing: 0em
  tamil-body:
    fontFamily: Anek Tamil Variable
    fontSize: 1rem
    fontWeight: 450
    lineHeight: 1.75
    letterSpacing: 0em
rounded:
  none: 0px
  sm: 12px
  md: 20px
  lg: 28px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 40px
  gutter: 20px
  touch: 48px
  voice: 60px
motion:
  state-change:
    duration: 160ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
  surface-enter:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
  surface-exit:
    duration: 160ms
    delay: 0ms
    timingFunction: cubic-bezier(0.4, 0, 1, 1)
  level-fill:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
components:
  voice-button:
    backgroundColor: "{colors.coin}"
    textColor: "{colors.on-coin}"
    rounded: "{rounded.full}"
    size: "{spacing.voice}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.full}"
    height: 52px
    padding: 0 24px
  button-primary-dark:
    backgroundColor: "{colors.dark.on-surface}"
    textColor: "{colors.light.on-surface}"
  calendar-card:
    backgroundColor: "{colors.calendar}"
    textColor: "{colors.on-calendar}"
  button-glass:
    backgroundColor: "{colors.light.glass}"
    textColor: "{colors.light.on-surface}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.full}"
    height: 52px
    padding: 0 24px
  button-glass-dark:
    backgroundColor: "{colors.dark.glass}"
    textColor: "{colors.dark.on-surface}"
  pane:
    backgroundColor: "{colors.light.pane}"
    textColor: "{colors.light.on-surface}"
    rounded: "{rounded.lg}"
    padding: "{spacing.lg}"
  pane-dark:
    backgroundColor: "{colors.dark.pane}"
    textColor: "{colors.dark.on-surface}"
  caption:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.light.on-surface-muted}"
    typography: "{typography.small}"
  caption-dark:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.on-surface-muted}"
  good-note:
    backgroundColor: "{colors.light.canvas-deep}"
    textColor: "{colors.light.good-text}"
  good-note-dark:
    backgroundColor: "{colors.dark.pane}"
    textColor: "{colors.dark.good-text}"
  tab-bar:
    backgroundColor: "{colors.light.glass}"
    textColor: "{colors.light.on-surface}"
    typography: "{typography.small}"
    rounded: "{rounded.full}"
    height: 64px
    padding: "{spacing.xs}"
  input-field:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.light.on-surface}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    height: 52px
    padding: 0 16px
  input-error:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.error}"
  button-delete:
    backgroundColor: "{colors.error}"
    textColor: "{colors.on-error}"
    rounded: "{rounded.full}"
---

# Home Khazanchi design

## Overview

Home Khazanchi looks like a tidy desk: grey table, white paper, gold coins. The room is quiet, so the family's number is the loudest thing on the screen.

A khazanchi is a treasurer, so the drawn objects come from a treasurer's desk:

- **The gold coin** is the voice button and the coin in the promise.
- **The coin stack** shows one week of spending.
- **The ticket** shows the seven days of this week.
- **The calendar card** shows a bill that comes soon.
- **The tick line** shows a level, such as a goal or a budget.

The person is often tired, holds a phone in one hand, and has a baby nearby. The screen must feel calm, clear and quick. It must never blame.

This is a tool, so it opens on the voice button. It has no marketing banner.

The styles live in `@ui/theme.py`, and the drawn objects live in `@ui/parts.py`.

## Colors

The interface is grey, white and near black. Color belongs to objects, not to decoration.

- **Ink (#2B2B2D), `primary`:** the main button, the chosen tab and the chosen day.
- **Gold (#F7BD31), `coin`:** the voice button and coins. Use it nowhere else.
- **Coral (#F3685F), `calendar`:** the top of a calendar card.
- **Green (#00B040), `level`:** the filled part of a tick line, and today's dot. It shows a level. It does not mean "good spending".
- **Error (#A3262A):** a field that needs a correction, and a delete. Never use it for spending.

Extra spending is not an error. Show it with a blue up arrow, a name and an amount in ink. A tall coin stack keeps an ink label, because high spending is not good news and not a failure.

The dark theme turns the desk to charcoal, and the main button to white. The coins and the calendar cards keep their colors.

| Pair, worst case | Light | Dark |
| --- | --- | --- |
| Text on its background | 12.2:1 | 13.0:1 |
| Muted text on its background | 5.1:1 | 6.9:1 |
| Faded ₹ sign, large text only | 3.2:1 | 4.3:1 |

Body text needs 4.5:1 or more. The faded ₹ sign is always large, and the number next to it is in ink.

## Typography

Use one family: **Anek Tamil**, a variable font. One file set holds Tamil letters, Latin letters and the ₹ sign, so "auto ku 80, ஸ்விகி 450" looks like one voice. It is open source under the SIL Open Font License.

There are three body sizes. The amount and the wordmark sit outside this limit.

| Role | Size | Weight | Use |
| --- | --- | --- | --- |
| `display-amount` | 44 to 60px, fluid | 700 | One amount on a screen |
| `wordmark` | 28px | 750 | The app name |
| `heading` | 24px | 650 | Start of a section |
| `body` | 16px | 450 or 650 | Sentences, buttons, list rows |
| `small` | 15px | 500 | Dates, notes, tab labels |

- Scale the amount with `clamp(2.75rem, 2rem + 4vw, 4.5rem)`. Never use `vw` alone, because then the text does not grow with the user's setting.
- Give amounts `font-variant-numeric: tabular-nums`. Do not add a monospace font.
- Text on glass is one weight step heavier than text on a solid surface. This is why body starts at 450.
- Fade the ₹ sign in the large amount. The number is the message.
- In the promise, fade the first part and keep the second part in ink.
- Tamil needs more height: line-height 1.75 for body and 1.45 for headings. Never change the letter spacing of Tamil.
- Put `lang="ta"` on every Tamil element.
- Keep a sentence at 65 characters or fewer with `max-inline-size: 65ch`.
- Use the `woff2` files with `font-display: swap`. Preload the Latin file, and let the browser get the Tamil file when it needs it.
- Fallback stack: `"Anek Tamil Variable", "Noto Sans Tamil", system-ui, sans-serif`.

## Layout

The layout is one column of white paper on grey. Space groups things. Boxes do not.

- All spacing comes from an 8px grid, with a 4px half step.
- The page margin is 20px, so the panes float on the grey.
- The gap between panes is 16px. The gap between sections is 40px.
- The column is `min(100% - 40px, 34rem)`.
- At `60em` the page gets a second column: log on the left, review on the right. The content sets this point, because lines get too long there.
- Panes use container queries, so the same pane works in both columns.
- The voice button sits in the lower half of the phone screen, where the thumb reaches it.
- The tab bar floats above `env(safe-area-inset-bottom)`. The page needs `viewport-fit=cover`.
- Every target is at least 48px. Use larger padding for `(pointer: coarse)`.
- Use logical properties such as `margin-inline` and `padding-block`.
- Wide tables scroll inside their own box. The page never scrolls sideways.
- All five tabs stay visible: Talk, Entries, Review, Savings, Deals. The round icon at the top opens the family's own page, because a family needs it only now and then.
- The page fades out behind the tab bar, so no half line shows above or below it.

## Elevation & Depth

Depth comes from soft light on paper. Glass is for the tab bar, because content moves under it.

| Level | Name | Use | Material |
| --- | --- | --- | --- |
| 0 | Desk | Canvas | Grey gradient |
| 1 | Paper | Panes, forms, buttons, switches | White, thin rim, soft shadow |
| 2 | Glass | Tab bar | `glass` color with `blur(24px) saturate(1.5)` |
| 3 | Object | Coin, calendar card | A darker lower edge, so it looks thick |

- **Shadow for paper:** a 1px contact shadow and a wide, soft one.
- Do not put a pane inside a pane.
- Do not put glass on glass.

## Shapes

- Controls are capsules. Panes use 28px corners. Calendar cards use 18px.
- **Ticket:** a dashed line with a half circle cut from each side. Use it for the week only.
- **Coin stack:** the number of coins follows the amount. All stacks in one row use the same scale. Gold is the week in the review, and silver is an earlier week.
- **Tick line:** 40 short lines. The text next to it gives the same facts in words.
- **Category icons** are emoji, so each phone draws them in its own style.
- **Interface icons** are simple lines.

## Motion & Micro-interaction

Things move only when something changes. Nothing loops while the person reads.

- **Press:** 160ms.
- **Saved icon:** it lands from 8px above, in 240ms.
- **Tick line:** the lines fill from the start to the end, once.
- Name each property in a transition. Never write `transition: all`.
- With `prefers-reduced-motion: reduce`, show the end state at once.

## Voice & Content Strategy

- **Tone of voice:** calm, warm, exact. Speak like a helpful cousin who is good with money. Do not scold, cheer loudly or sell.
- **Capitalization:** sentence case everywhere. No labels in all capitals.
- **Terminology:** use expense, extra this week, usual, win, step, Sunday review, book, partner and set aside. Do not say leak, spend tracker, overspend, budget failure or streak.
- **Extra and savings:** extra is this week minus a usual week. Less extra is not yet a saving.
- **Button and action labels:** name the result: "Read my expenses", "Keep this step", "Record it". Do not use "Submit" or "OK".
- **Empty states:** say what comes next: "Your first review comes on Sunday. Log a few days first."
- **Error states:** say what happened and what to do: "I could not read the reply. Fill in the row by hand, or try again."
- **Numbers:** write ₹ with no space and Indian grouping: ₹1,50,000. Round to whole rupees. Write dates as 20 Dec.
- **Tamil:** a Tamil speaker checks every sentence. Tamil and English versions carry the same facts.
- **Length:** one idea in a sentence. No em dashes, and no small label above a heading.

## Components

- **Voice button.** A 60px gold coin with a microphone. It is the only gold control.
- **Promise.** One sentence in two tones, with a coin inside it.
- **Week ticket.** Seven days. A logged day has a check. Any other day has a dot, never a cross. The chosen day is a dark pill. The lower part shows that day.
- **Calendar card.** Date, amount and name of one bill. Three cards at most.
- **Coin stacks.** Up to five weeks, oldest first.
- **Entry row.** Icon, shop and amount on the first line. Category, account and person on the second line. A tap opens the edit form.
- **Saved.** The category icon with a green check, the amount, then Undo and Log another.
- **Answer before a purchase.** Item, price, up to three facts, then the choices. All choices look equal. A dark "Buy it" button would push the family.
- **Extra row.** Name, amount above usual and reason. Three rows at most, in one card. A tap opens the sum.
- **Tab bar.** Glass capsule with five tabs: Talk, Entries, Review, Savings, Deals.
- **Insight signal.** One object for each kind, the same on every page: a blue up arrow for extra spending, a green tag for a deal, a gold coin for a win, a calendar page for a bill. The word is always next to the object. `@ui/signals.py` draws them.
- **Review hero.** The extra total first, then one bar for each kind: grey is usual, blue is extra.
- **Review player.** Four short lines, about 20 seconds. CC shows the Tamil line and its English, and the card that it speaks about gets an outline.
- **Microphone.** To stop a recording is to send it. While it records, a line says how to finish.
- **Explore.** One sentence, one chart, up to three facts. The filters show what was understood.
- **Range band.** A grey band for the weekly range and a pin for this week. The title says above, inside or below.
- **Deals total.** One large green price tag, the only colored card. The Deals tab shows the same count.
- **Deal badge.** A short name on a color, drawn by us. Never a company's own logo.
- **Deal card.** Old price struck out, new price next to it, and the difference on a green tag. A deal that does not pay has a dashed edge and a grey tag.
- **Insight on the Talk page.** One signal and one button: extra spending first, else a deal, else a bill that comes soon.
- **First screen.** One example, from the spoken words to the entries to what was extra. One dark button.
- **Buttons.** One dark button in a section. Other buttons are white paper.
- **Inputs.** The label sits above the field and stays visible.
- **Focus ring.** 3px in ink, with a 2px gap, on `:focus-visible`.

## Do's and Don'ts

- Do let the amount be the largest thing on the screen. Don't add a second large number.
- Do keep gold for coins. Don't use gold for text or lines.
- Do use a drawn object when it shows a fact. Don't use one as decoration.
- Do show a missed day as a dot. Don't show a cross or a zero.
- Do keep one family and three body sizes. Don't use text below 14px.
- Do write labels in sentence case. Don't use small capitals or a monospace font, because Tamil has no match for them.
- Do test Tamil text in every component. Don't cut it with a fixed height.
- Do check the screen in light, dark, 200% text size and reduced motion.

## Implementation

The app runs on Streamlit.

- `.streamlit/config.toml` holds the theme colors and the font files.
- `@ui/theme.py` styles the Streamlit parts, and holds the light and dark values.
- `@ui/parts.py` draws the objects. Streamlit removes inline SVG, so each drawing is an image.

Real liquid glass, which bends the page behind it, needs `@moerat/liquid-glass` and a page that we control. The tab bar uses frosted glass until the app leaves Streamlit.

| Setting | What the app does |
| --- | --- |
| `prefers-reduced-motion: reduce` | Shows the end state |
| `prefers-reduced-transparency: reduce` | Uses a solid tab bar |
| `prefers-contrast: more` | Uses solid panes and a solid tab bar |

## Source Map

| Source | What we took from it | Where we differ, and why |
| --- | --- | --- |
| Travel budget video, 26 Dec 2026 | Grey and white palette, faded currency sign, tick line, week ticket, calendar cards, coin stacks, saved screen | No small capitals in a monospace font. No exact "left today" amount, because it can raise spending. All drawings are our own. |
| Gemini frontend design | Look drawn from real objects, three body sizes, no hero for a tool | None |
| DESIGN.md spec | Token names, section order, file references | We add Implementation and Source Map |
| Atmospheric Glass, unzoid Liquid Glass | Glass tab bar, soft shadow, 8px grid | Glass on one part only |
| web.dev Learn Design | Fluid type, touch targets, themes, focus, safe areas | The 4.5:1 contrast and 48px target are our numbers |

## The spark: how the app shows Sarvam

- One mark, a four-pointed star in the gold of the coin. It is ours. Never a logo of another company.
- It stands only where a Sarvam model hears, reads or speaks. A sum by Python gets no spark.
- **Listening:** rings leave the coin. **Thinking:** the spark breathes and light runs over the words.
  **Speaking:** the spark moves with the real loudness of the voice.
- It is small and quiet: 16px next to a line, one to a card. With reduced motion, it stands still.
- "Powered by Sarvam" is text under the name of the app, on each page.
