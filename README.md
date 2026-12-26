# Home Khazanchi

Say what you spent, in your own language. Every Sunday, hear where your money leaked.
Sarvam Year-End Hackathon, "Save More Money" track.

```
Speak or type -> check -> entries -> Sunday review -> one step for next week
```

## What it does

- Starts with a short talk: who the family is and what it saves for. Each part can be skipped.
- Asks one question a day at most, when an entry is not clear, and keeps the answer as a fact
- Reads several expenses from one mixed Tamil and English sentence
- Shows every entry for a check before it saves, then opens the entries page
- Keeps expenses, income and transfers by day, with search, filters, edit, delete and undo
- Shows account balances, who spent what, category budgets and recurring entries
- Opens the review only after four logged days
- Gives a Sunday review: one win, up to three leaks, one step. Tamil voice and English text.
- Checks last week's step in the next review
- Keeps one goal with a photo. The family records what it sets aside.
- Counts days without punishment: "5 of 7 days", "No spend today" and "Welcome back"
- Shows one nudge a week at most, on the 5th delivery order in 7 days
- Reads the total from a bill photo
- Answers a question before a purchase, with facts from the book and no verdict
- Shows one fact about the day after 6 PM
- Shows live scenarios in the demo book, with each Sarvam call, its time and its cost

## Sarvam products used

| Product | Job |
| --- | --- |
| Saaras v4 | Speech to text |
| Sarvam-105B | Text to expense rows |
| Bulbul v4 Flash | Speaks the review and the saved expenses in Tamil |
| Sarvam Vision (Doc AI) | Reads bill photos |

Python does all the sums. No model decides a number in the review.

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

## Put it online

A phone allows the microphone only on an HTTPS address.

1. On Streamlit Community Cloud, choose this repo, the branch and `app.py`.
2. In Secrets, add `SARVAM_API_KEY = "..."`. Do not add `LOCAL_MODE`.

Each visitor gets a separate book, named by a random code in the page link. The link works like
a key: anyone who has it can open the book. The app has no login yet. The host can lose files,
so download the CSV often.

## Test

    python -m pip install -r requirements-dev.txt
    python -m pytest                      # no key needed, no credit used
    python -m evals.run                   # scores the real models, uses credit
    python -m evals.run --only log,intent --limit 3    # a small, cheap run
    python -m evals.run voice_test        # also your recordings, 01.wav to 20.wav
    python make_demo_audio.py             # saves the demo voice for a safe demo

Each evals run compares its cases with the last run, and keeps the results in `evals/history/`.

## Where things are

| File | Job |
| --- | --- |
| `app.py`, `ui/`, `onboarding.py` | Screens and glass style (see `DESIGN.md`) |
| `config.py` | Names, shops, groups, voice and speech mode |
| `core/advisor.py` | Ask before you buy: facts, fixed replies and the wording check |
| `core/home.py`, `ui/welcome.py` | The first talk with a new family |
| `core/asker.py`, `core/facts.py` | The daily question, and what the family told us |
| `core/daily.py` | The evening line |
| `evals/` | Test sentences with known answers, and the scorer |
| `core/ledger.py` | Balances, totals and search |
| `core/review.py` | Rules of the Sunday review |
| `core/speech.py` | Tamil and English sentences |
| `core/sarvam.py` | All Sarvam calls |
| `core/db.py`, `core/store.py`, `core/books.py` | The book files |
| `core/demo.py` | Made-up demo family |
