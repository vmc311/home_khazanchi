---
version: alpha
name: Home Khazanchi
description: Liquid glass over still water. A calm, warm money book for Tamil and English speaking homes.
colors:
  primary: "#00535F"
  on-primary: "#FFFFFF"
  accent: "#FFB21A"
  on-accent: "#2B1A00"
  accent-pressed: "#F09E00"
  error: "#A3262A"
  on-error: "#FFFFFF"
  light:
    canvas-top: "#E6F7F5"
    canvas-mid: "#A9DEDC"
    canvas-deep: "#5DB8BF"
    surface: "#F1FAF9"
    pane: "rgba(255, 255, 255, 0.74)"
    glass: "rgba(255, 255, 255, 0.46)"
    on-surface: "#04262D"
    on-surface-muted: "#33565C"
    link: "#00535F"
    hairline: "rgba(4, 38, 45, 0.14)"
    rim: "rgba(255, 255, 255, 0.85)"
  dark:
    canvas-top: "#0B5560"
    canvas-mid: "#06363F"
    canvas-deep: "#021B21"
    surface: "#07333B"
    pane: "rgba(3, 34, 41, 0.72)"
    glass: "rgba(3, 34, 41, 0.50)"
    on-surface: "#EAF7F6"
    on-surface-muted: "#A9C9CB"
    link: "#8FE0E3"
    hairline: "rgba(234, 247, 246, 0.16)"
    rim: "rgba(234, 247, 246, 0.34)"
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
    fontSize: 1.125rem
    fontWeight: 450
    lineHeight: 1.5
  body-strong:
    fontFamily: Anek Tamil Variable
    fontSize: 1.125rem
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
    fontSize: 1.125rem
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
  voice: 112px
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
  water-level:
    duration: 700ms
    delay: 80ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
components:
  voice-button:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.full}"
    size: "{spacing.voice}"
  voice-button-pressed:
    backgroundColor: "{colors.accent-pressed}"
    textColor: "{colors.on-accent}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.full}"
    height: 52px
    padding: 0 24px
  button-primary-dark:
    backgroundColor: "{colors.dark.link}"
    textColor: "{colors.light.on-surface}"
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
  link:
    backgroundColor: "{colors.light.surface}"
    textColor: "{colors.light.link}"
  link-dark:
    backgroundColor: "{colors.dark.surface}"
    textColor: "{colors.dark.link}"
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

Home Khazanchi looks like clear glass over still water. Money is the water. The family keeps it in a vessel, and the Sunday review shows where it leaked.

The look comes from things that a Tamil home already knows:

- **Water** gives the canvas its color and light.
- **The kudam**, a round water pot, gives the goal its shape.
- **The kolam**, the line drawing made each morning around dots, shows the seven days of the week.
- **The marigold** gives one warm color to the voice button.

The person is often tired, holds a phone in one hand, and has a baby nearby. The screen must feel calm, warm and quick. It must never blame.

This is a tool, so it opens on the voice button. It has no marketing banner. Boldness goes to two places only: the voice button and the amount.

The canonical styles live in `@design/preview.html`.

## Colors

Peacock and marigold carry the brand. Water tints carry the space behind them.

- **Peacock (#00535F), `primary`:** chosen tabs, links, progress and the save button.
- **Marigold (#FFB21A), `accent`:** the voice button and today's dot. Use it nowhere else.
- **Ink (#04262D), `light.on-surface`:** text and amounts in the light theme.
- **Foam (#EAF7F6), `dark.on-surface`:** text and amounts in the dark theme.
- **Water, `canvas-*`:** three stops of one gradient, from the top of the page to the bottom.
- **Error (#A3262A):** a field that needs a correction, and the delete button. Never use it for spending.

A leak is not an error. Show it with a drop shape, a name and an amount in ink. Do not use red, green or a warning color for money.

Follow the theme of the phone. Set `color-scheme: light dark`, and give `theme-color` one value for each theme. Declare all colors once as custom properties, then change only those values in the dark theme.

Text contrast must be 4.5:1 or more. Measure it against the pane over its worst canvas color, not against white. The table shows the measured results.

| Pair | Light | Dark |
| --- | --- | --- |
| Text on pane, worst canvas | 12.9:1 | 12.8:1 |
| Muted text on pane, worst canvas | 6.5:1 | 7.9:1 |
| Text on glass, worst canvas | 10.2:1 | 11.0:1 |

## Typography

Use one family: **Anek Tamil**, a variable font. One file set holds Tamil letters, Latin letters and the ₹ sign, so "auto ku 80, ஸ்விகி 450" looks like one voice. It is open source under the SIL Open Font License.

There are three body sizes. The amount and the wordmark sit outside this limit.

| Role | Size | Weight | Use |
| --- | --- | --- | --- |
| `display-amount` | 56px, fluid | 700 | One amount on a screen |
| `wordmark` | 28px | 750 | The app name |
| `heading` | 24px | 650 | Start of a section |
| `body` | 18px | 450 or 650 | Sentences, buttons, list rows |
| `small` | 15px | 500 | Dates, notes, tab labels |

- Scale the amount with `clamp(2.75rem, 2rem + 4vw, 4.5rem)`. Never use `vw` alone, because then the text does not grow with the user's setting.
- Give amounts `font-variant-numeric: tabular-nums`. Do not add a monospace font.
- Text on glass is one weight step heavier than text on a solid surface. This is why body starts at 450.
- Tamil needs more height: line-height 1.75 for body and 1.45 for headings. Never change the letter spacing of Tamil.
- Put `lang="ta"` on every Tamil element.
- Keep a sentence at 65 characters or fewer with `max-inline-size: 65ch`.
- Use the `woff2` files with `font-display: swap`. Preload the Latin file, and let the browser get the Tamil file when it needs it.
- Fallback stack: `"Anek Tamil Variable", "Noto Sans Tamil", system-ui, sans-serif`.

## Layout

The layout is one column that floats on the water. Space groups things. Boxes do not.

- All spacing comes from an 8px grid, with a 4px half step.
- The page margin is 20px, so the water stays visible at the edges.
- The gap between panes is 16px. The gap between sections is 40px.
- The column is `min(100% - 40px, 34rem)`.
- At `60em` the page gets a second column: log on the left, review on the right. The content sets this point, because lines get too long there.
- Panes use container queries, so the same pane works in both columns.
- The voice button sits in the lower half of the phone screen, where the thumb reaches it.
- The tab bar floats above `env(safe-area-inset-bottom)`. The page needs `viewport-fit=cover`.
- Every target is at least 48px. Use larger padding for `(pointer: coarse)`.
- Use logical properties such as `margin-inline` and `padding-block`.
- Wide tables scroll inside their own box. The page never scrolls sideways.
- All five tabs stay visible: Log, Entries, Review, Goal, More. Do not hide navigation behind a menu button.

## Elevation & Depth

Depth comes from light and refraction, not from dark shadows. Glass is for controls that float. Text that people read sits on a pane, which is milky and quiet.

| Level | Name | Use | Material |
| --- | --- | --- | --- |
| 0 | Water | Canvas | Gradient, two soft lights, faint kolam lines |
| 1 | Pane | Review, goal, forms | `pane` color, `blur(20px)`, rim, no shadow |
| 2 | Glass | Tab bar, book switch, glass buttons | Real liquid glass, or `glass` color with `blur(24px) saturate(1.5)` |
| 3 | Lens | Chosen tab while a finger moves it | Clear liquid glass, refraction at the rim |

- **Rim:** a 1px border in the `rim` color. Add an inner highlight on the top edge, as if light comes from above.
- **Shadow:** only on levels 2 and 3: `0 8px 32px rgba(4, 38, 45, 0.14)`.
- **Limit:** at most three liquid glass surfaces on one screen. This keeps cheap phones fast.
- **Never put glass on glass.** Do not put a pane inside a pane.
- The kolam lines on the water give the glass something to bend. Keep them below 10% opacity, so they do not disturb text.

## Shapes

Shapes are round and full, like a water pot.

- Controls are capsules: `rounded.full`.
- Panes use 28px. Inputs use 20px.
- Nested corners share one center: inner radius = outer radius − the gap between them.
- Icons are SVG lines, 2px thick, with round ends, on a 24px grid. They use `currentColor`.
- An icon next to a word is `aria-hidden`. An icon alone needs a name for screen readers.

Three shapes belong to this app. Use each for one meaning only.

- **The kudam** shows the goal. The water level is the share that the family set aside.
- **The kolam row** shows the week. It has seven dots. A logged day gets a round loop around its dot. The loops of two days in a row cross each other. A missed day keeps its dot, with no mark against it.
- **The drop** marks a leak. The area of the drop follows the amount.

## Motion & Micro-interaction

Water moves only when something changes. Nothing floats, bobs or loops while the person reads.

- **Press:** the control changes scale to 0.97 in 160ms. The voice button lights up at the rim.
- **Pane enters:** opacity and an 8px rise in 240ms. A pane leaves in 160ms.
- **Kolam loop:** it draws once after the first save of the day, in 240ms.
- **Water level:** it rises once when the amount changes, in 700ms. This is the only slow motion in the app.
- **While the app listens:** the ring around the voice button follows the loudness of the voice. This shows that the microphone works.
- Name each property in a transition: `transform`, `opacity`. Never write `transition: all`.
- With `prefers-reduced-motion: reduce`, show the end state at once.

## Voice & Content Strategy

- **Tone of voice:** calm, warm, exact. Speak like a helpful cousin who is good with money. Do not scold, cheer loudly or sell.
- **Capitalization:** sentence case everywhere. No labels in all capitals.
- **Terminology:** use expense, leak, win, step, Sunday review, book, partner and set aside. Do not say spend tracker, overspend, budget failure or streak.
- **Leaks and savings:** a leak is money to look at. Never call it a saving.
- **Button and action labels:** name the result: "Read my expenses", "Keep this step", "Record it". Do not use "Submit" or "OK".
- **Empty states:** say what comes next: "Your first review comes on Sunday. Log a few days first."
- **Error states:** say what happened and what to do: "I could not read the reply. Fill in the row by hand, or try again."
- **Numbers:** write ₹ with no space and Indian grouping: ₹1,50,000. Round to whole rupees. Write dates as 20 Dec.
- **Tamil:** a Tamil speaker checks every sentence. Tamil and English versions carry the same facts.
- **Length:** one idea in a sentence. No em dashes, and no small label above a heading.

## Components

Each component has a marked example in the preview page.

- **Voice button** → `@design/preview.html#voice-button`. A 112px marigold circle with a microphone. It is the only marigold control. Its label sits below it. States: ready, listening, reading, failed.
- **Kolam week** → `@design/preview.html#kolam-week`. Seven dots with loops, and the text "5 of 7 days". The text carries the meaning for screen readers.
- **Leak row** → `@design/preview.html#leak-row`. Drop, name, reason and amount. Rows share one pane and use a hairline between them. At most three rows.
- **Win line** → `@design/preview.html#win-line`. One sentence in the heading style. It always comes before the leaks.
- **Step choice** → `@design/preview.html#step-choice`. Radio rows, then one button: "Keep this step".
- **Kudam goal** → `@design/preview.html#kudam-goal`. The pot, the amount and the plan for a month.
- **Entry row** → One button for each entry in `ui/entries.py`. Icon, shop and amount on the first line. Category, account and person on the second line. Days are the headings.
- **Tab bar** → `@design/preview.html#tab-bar`. Glass capsule with five tabs: Log, Entries, Review, Goal, More. The chosen tab has a pill, a heavier weight and `aria-current`.
- **Book switch** → `@design/preview.html#book-switch`. Two joined segments: "My book" and "Demo family".
- **Buttons.** One `button-primary` in a section. In the dark theme it is pale water with ink text. Use `button-glass` for a second action only when the task needs it.
- **Inputs.** The label sits above the field and stays visible. Use `inputmode="decimal"` for amounts. An error has an icon and a sentence, not only a color.
- **Expense table.** Shop first, then amount, then category. Amounts align at the end of the line.
- **Focus ring.** 3px in `primary`, with a 2px gap, on `:focus-visible`. Use `link` in the dark theme.

## Do's and Don'ts

- Do open on the voice button. Don't add a hero banner.
- Do use marigold for one control on a screen. Don't use it for decoration.
- Do put sentences and amounts on a pane. Don't put them on clear glass.
- Do show leaks with a drop, a name and an amount. Don't use red for spending.
- Do show missed days as plain dots. Don't show a broken line, a cross or a zero.
- Do group with space and hairlines. Don't put a card inside a card.
- Do keep one family and three body sizes. Don't use text below 15px.
- Do test Tamil text in every component. Don't cut it with a fixed height.
- Do keep words in the page. Don't put words inside an image.
- Do check the screen in light, dark, 200% text size and reduced motion.

## Implementation

There are two ways to make the glass. Both use the same tokens.

```
Can the browser run WebGL2 in a worker?
   |                         |
  yes                        no, or the user asks for less
   |                         |
   v                         v
Liquid glass library     CSS glass: blur + rim
(bends the water)        (frosts the water)
```

1. **Liquid glass:** `@moerat/liquid-glass` from the unzoid repo, MIT license. It draws the glass on a canvas behind real HTML, so text and buttons stay accessible. Start with `material: "regular"`. Use `"clear"` only for the lens.
2. **CSS glass:** `backdrop-filter` with the `glass` color. Show it until the library adds `data-lg-entered`, and keep it when the library cannot run.

**The Streamlit app starts with CSS glass.** Put colors and fonts in `.streamlit/config.toml`, and the rest in one style block. The library does not see inside iframes, and Streamlit controls its own page. Test the library there before you depend on it.

Respect these user settings:

| Setting | What the app does |
| --- | --- |
| `prefers-reduced-motion: reduce` | Shows the end state, with no springs |
| `prefers-reduced-transparency: reduce` | Uses the solid `surface` color, with no blur |
| `prefers-contrast: more` | Uses the solid `surface` color and a 2px ink border |
| `forced-colors: active` | Removes the glass and keeps system colors |

## Source Map

| Source | What we took from it | Where we differ, and why |
| --- | --- | --- |
| Gemini frontend design | Look drawn from real materials, one accent, three body sizes, no hero for a tool, no small labels above headings, 390 × 844 check | None |
| DESIGN.md spec | Token names, section order, component references | We add Implementation and Source Map. The spec allows extra sections. |
| Atmospheric Glass | 8px grid, 20px blur, 1px rim, soft shadow, heavier text on glass | No purple or pink. No 12px labels. Reading text sits on a milkier pane, because amounts must be easy to read. |
| web.dev Learn Design | Fluid type, logical properties, content breakpoints, touch targets, themes, focus, `lang`, safe areas | The 4.5:1 contrast and 48px target are our numbers. The course pages that we read give none. |
| unzoid Liquid Glass | Refraction, regular and clear materials, corners with one center, fallback | At most three surfaces on a screen, to protect cheap phones |
