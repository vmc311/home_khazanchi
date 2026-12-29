# Home Khazanchi

**Say what you spent. Your khazanchi keeps count.** Powered by Sarvam.

A *khazanchi* is the person who looks after a family's money. This one listens in Tamil, Hindi, Kannada,
English or a mix, writes the book for you, answers questions about it, and tells you by voice where you spent
more than usual.

**Try it:** [home-khazanchi.streamlit.app](https://home-khazanchi.streamlit.app/?embed=true), then
**Try the demo**. No login. The demo family is made up.

Sarvam Year-End Hackathon, track: **Save More Money**.

![Talk, ask, and hear the review](assets/readme.png)

## The problem

Families do not fill in expense apps. Typing each spend takes too long, the apps speak English, and a
chart does not say what to do next. So the money goes, and nobody knows where.

## Try these five things

1. **Talk.** Tap the coin and say "auto ku 80, Swiggy la 450". To stop is to send. Check, then save.
2. **Ask.** On Track, ask "Swiggy la pona maasam evvalavu?" or "Which month was the costliest?".
3. **Decide.** Ask "onnara latcham ku bike vaangalama?". It shows what the purchase does to your money.
4. **Listen.** On Improve, tap **Listen**. The review speaks, with captions, and marks each card.
5. **Import.** On Talk, add a screenshot of your UPI history instead of typing a whole day.

New here? The **?** at the top opens a short guide with a voice, in four languages.

## How Sarvam is used

| Product | Job |
| --- | --- |
| Saaras v4 | Hears expenses and questions, and finds the language |
| Sarvam-105B | Turns a mixed sentence into entries, and a question into a query. Words the answer before a purchase. |
| Bulbul v4 Flash | Speaks the review, the saved entries and the guide |
| Sarvam Vision (Document AI) | Reads bill photos and UPI screenshots |
| Mayura | Turns the Tamil review into Hindi, Kannada or English |

**The model never does a sum.** Sarvam turns words into data, and Python does all the arithmetic. The
model does not see your list of entries. Each reply is checked field by field, and the family confirms
every entry before it is saved.

```
Voice -> Saaras -> Sarvam-105B -> check by Python -> the family confirms -> the book
Question -> Saaras -> Sarvam-105B -> a query -> Python does the sums -> answer and chart
The book -> Python finds what is extra -> Tamil sentences -> Bulbul speaks
```

The gold spark marks the places where Sarvam works. It ripples while it listens, shines while it reads,
and moves with the real loudness of the voice while it speaks.

## The pages

| Page | What it answers |
| --- | --- |
| Home | How much is safe to spend each day until the next salary? |
| Plan | What are our budgets, income, bills and goal? |
| Talk | What did we spend? By voice, text, bill photo or UPI screenshot |
| Track | Where did the money go? Ask it, or look through the entries |
| Improve | What was extra last week, and what is one thing to change? With checked deals |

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

## Put it online

A phone allows the microphone only on an HTTPS address.

1. On Streamlit Community Cloud, choose this repo, the branch and `app.py`.
2. In Secrets, add `SARVAM_API_KEY = "..."`. Do not add `LOCAL_MODE`.

Each visitor gets a separate book, named by a random code in the page link. The link works like
a key: anyone who has it can open the book. The app has no login yet. The host can lose files,
so download the CSV often.

## Privacy and limits

- Sarvam receives voice, text, bill photos, and the names of people and accounts.
- The voice guide is a set of saved files, so it sends nothing.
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
- Hindi, Kannada and English reviews are machine translations of the Tamil one.
- Tamil, Hindi and Kannada speakers must still check the sentences in `core/guide.py`, `core/speech.py`, `core/advisor.py`,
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
    python make_guide_audio.py            # makes the voice of the guide again

Each evals run compares its cases with the last run, and keeps the results in
`evals/history/`. The report is `evals/report.md`.

## Where things are

| File | Job |
| --- | --- |
| `app.py`, `ui/` | Screens. `ui/hub.py` puts Home, Plan, Track and Improve together. |
| `ui/log.py`, `ui/khazanchi.py`, `ui/explore.py` | Talk, the question box, and the answer to a question |
| `ui/voice.py`, `ui/player.py`, `ui/guide.py` | The spark, the spoken review with captions, and the guide |
| `ui/theme.py`, `DESIGN.md` | The look and its rules |
| `core/sarvam.py` | All Sarvam calls |
| `core/explore.py` | From a question to a checked query, and the sums |
| `core/review.py`, `core/speech.py`, `core/lang.py` | Rules of the review, its sentences, and the language |
| `core/kpi.py`, `core/ledger.py`, `core/plan.py` | Money numbers, balances and the goal |
| `core/history.py` | Payments from a UPI screenshot |
| `core/deals.py` | Checked deals: prices, sources and sums |
| `core/db.py`, `core/store.py`, `core/books.py` | The book files |
| `core/demo.py` | The made-up demo family |
| `evals/` | Test sentences with known answers, and the scorer |
| `tests/` | Tests that need no key |
