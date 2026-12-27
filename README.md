# Home Khazanchi

A money book for the home that you can talk to, in Tamil, English or a mix.
Say what you spent, ask before you buy, and hear a review each Sunday.

```
First talk -> Speak or type -> Check -> Entries -> Evening line -> Sunday review -> One step
                    |
                    +-> Ask before you buy -> Facts -> Buy it, or wait one day
```

## Status

| Phase | Content | State |
| --- | --- | --- |
| 1. Live prototype | Voice log, entries, ask before you buy, reviews, live scenarios, evals | Built. Waits for the first evals with a real key. |
| 2. Know the family | First talk, saved facts, one question a day | Built. Waits for the same evals. |
| 3. Checked deals | Six deals with a source and a check date, compared with the book | First version built. A person must check the prices each month. |
| 4. Full money picture | Savings, loans and insurance, exact or as a range | First version built. Waits for the same evals. |
| 5. Family pilot | 10 homes for 3 weeks | Not started |

The tests use stand-ins for Sarvam. They prove the code, not the quality of the real answers.

## What it does

**Know the family**

- One first screen: start our book, or see a demo family. It comes once.
- A short first talk: names, one goal, the amount and the time. The family can skip each part.
- One question a day at most, when an entry is not clear. It never asks about a health payment that
  it recognises.
- "What you told me", behind the icon at the top, shows each saved fact. The family can change or delete it.

**Talk**

- Several expenses from one mixed sentence, a typed line or a bill photo
- A whole day from a screenshot of a UPI app's payment history. The app leaves out received and
  failed payments and those already in the book. One voice note explains the unclear ones.
- A check screen before each save, then the entries page
- "No spend today", "5 of 7 days" and "Welcome back", with no punishment for a missed day

**Entries**

- Expenses, income and transfers by day, with search, filters, edit, delete and undo
- Account balances, who spent what, budgets for categories, recurring entries and coming bills
- One goal with a photo. The family records what it sets aside. The app moves no money.

**Decide**

- Ask before you buy: up to three facts from the book, and no verdict. It never slows down a need.
- Evening line: one fact about the day, after 6 PM
- Sunday review: one win, what was extra this week, and one step. It opens after four logged days, and it
  checks last week's step. Numbered cards show each fact in the order of the voice.
- A delivery nudge, once a week at most, on the 5th delivery order in 7 days

**Savings**

- An overview first. The goal, and what the family owns and owes, each open their own page.
- Goal: one goal with a photo, and what the family sets aside
- Own and owe: what the family owns, owes and insures. One sentence fills several lines. Each amount
  can be exact or a range. Bank and card balances come from Entries.
- Up to three facts, such as "Your bank and cash money covers about 3.3 months of your usual needs"

**Deals**

- A card on the Talk page shows the family's own number. It appears only when a deal matches.
- Only for things that the family already pays for. Python compares each price with the
  entries, and also says when a deal does not pay.
- "Prepare it" shows the steps and opens the company's site. The family does the last step.
- After "I did it", the app warns the family if the old monthly payment comes again.

## Sarvam products used

| Product | Job |
| --- | --- |
| Saaras v4 | Speech to text |
| Sarvam-105B | Reads entries, questions, savings, the first talk and free answers. Words the answer before a purchase. |
| Bulbul v4 Flash | Speaks Tamil: reviews, answers, questions and saved expenses |
| Sarvam Vision (Doc AI) | Reads bill photos |

Python does all the sums. In an answer before a purchase, the model writes marks such as `[PRICE]`,
and Python puts in the real numbers.

## Run on your computer (Windows)

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env            (then paste your key into .env)
    .venv\Scripts\python check_setup.py
    .venv\Scripts\python -m streamlit run app.py

On Mac or Linux use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

If you have an older `.env`, add the line `LOCAL_MODE=1`. The app then opens your old
`expenses.db`. It updates that file once, so keep a copy first. Private and Business rows stay
in the file, but this version does not show them.

### Get a newer version

    git pull
    .venv\Scripts\python -m pip install -r requirements.txt

The app updates your book file by itself and keeps your rows. Copy `expenses.db` first.

## See it live

Open the app, choose **Try it**, then **See live scenarios** at the end of the Talk page. Each scenario
calls Sarvam at that moment. It shows what Sarvam heard and understood, the check, the time and
the cost. The demo family is made up.

## Put it online

A phone allows the microphone only on an HTTPS address.

1. On Streamlit Community Cloud, choose this repo, the branch and `app.py`.
2. In Secrets, add `SARVAM_API_KEY = "..."`. Do not add `LOCAL_MODE`.

Each visitor gets a separate book, named by a random code in the page link. The link works like
a key: anyone who has it can open the book. The app has no login yet. The host can lose files,
so download the CSV often.

## Privacy and limits

- Sarvam receives voice, text, bill photos, and the names of people and accounts.
- When a user taps to hear something, Sarvam also receives that sentence, with its amounts.
- Sarvam does not receive the list of entries, account balances or the last 4 digits.
- The app never asks for a full account or card number, a PIN, an OTP, PAN or Aadhaar.
- It gives no investment or loan advice.
- It gets no commission for a deal, and it sends no data to those companies.
- When a family says its savings aloud, Sarvam receives those amounts. Typed forms stay in the book.
- One visit can make 60 Sarvam calls. One book can make 30 voice notes and 10 worded answers a day.
- The page behind the icon at the top shows the Sarvam use of the month, as an estimate from list prices.

Known faults:

- The UPI reader is tested only with a made-up screenshot, not yet with a real one from each app.
- Two equal payments on one day can look "Already in your book". The family can tick them again.
- The app does not show a deal price that is older than 30 days. See "Check the deals again".
- Three deal prices (JioHotstar, Jio, Swiggy One) come from pages that are not official.
- A deal finds a plan by the shop name and the exact price, so a plan with another price is missed.
- Two partners who tap "yes, every month" at the same instant can make two monthly entries.
- The health filter is a list of words, so it can miss the name of a clinic.
- If you edit an expense that you called "one time", the app forgets that answer.
- A Tamil speaker must still check the sentences in `core/speech.py`, `core/advisor.py`,
  `core/asker.py`, `core/savings.py` and `ui/live.py`.

## Check the deals again

Do this once a month. The deals are in `DEALS` in `core/deals.py`.

1. Open the source of each deal. Use the company's own page if you can.
2. Correct the price and the conditions.
3. Change `checked` to today. Never change only the date.

## Test

    python -m pip install -r requirements-dev.txt
    python -m pytest                      # no key needed, no credit used
    python -m evals.run --limit 3         # a small, cheap run with the real models
    python -m evals.run                   # all 231 cases, about ₹5.20 before GST
    python -m evals.run --only log,intent # chosen sets
    python -m evals.run voice_test        # also your recordings, 01.wav to 20.wav
    python make_demo_audio.py             # saves the demo voice for a safe demo

Each evals run compares its cases with the last run, and keeps the results in
`evals/history/`. The report is `evals/report.md`.

## Where things are

| File | Job |
| --- | --- |
| `app.py`, `ui/`, `onboarding.py` | Screens |
| `ui/theme.py`, `ui/parts.py`, `DESIGN.md` | The look and its rules |
| `ui/live.py` | Live scenarios |
| `ui/signals.py`, `ui/insight.py` | One look for each kind of insight, and the one on the Talk page |
| `core/history.py`, `ui/history.py` | Payments from a UPI screenshot |
| `config.py` | Names, shops, groups, voice and speech mode |
| `core/advisor.py` | Ask before you buy: facts, fixed replies and the wording check |
| `core/home.py`, `ui/welcome.py` | The first talk with a new family |
| `core/asker.py`, `core/facts.py` | The daily question, and what the family told us |
| `core/deals.py`, `ui/deals.py` | Checked deals: prices, sources and sums |
| `core/savings.py`, `ui/savings.py` | What the family owns, owes and insures |
| `core/daily.py`, `core/reminder.py` | The evening line and the calendar file |
| `evals/` | Test sentences with known answers, and the scorer |
| `core/ledger.py` | Balances, totals and search |
| `core/review.py`, `core/plan.py` | Rules of the Sunday review, and the goal |
| `core/speech.py` | Tamil and English sentences |
| `core/sarvam.py` | All Sarvam calls |
| `core/db.py`, `core/store.py`, `core/books.py` | The book files |
| `core/demo.py` | Made-up demo family |
| `tests/` | Tests that need no key |

## Latest changes

**26 December 2026**

- Checked deals: six deals, compared with the family's own payments
- Savings page: savings, loans and insurance by voice or by hand
- New tabs: Talk, Entries, Review, Savings and Deals. More is now the icon at the top.
- Insight cards in the review, an overview and charts in Savings, and smaller text
- First talk with a new family, saved facts and one question a day
- Ask before you buy, a wish list, the evening line and the cost meter
- Live scenarios with "Run all", and 231 eval cases
- Entries page with income, transfers, accounts, budgets and recurring entries
- New look: grey paper, gold coins, week ticket, calendar cards and coin stacks
- Sunday review with Tamil voice, a goal, and a separate book for each visitor
- Removed: the clinic demo, the Business book, the private checkbox and the fuel card tip
