# Home Khazanchi

A family's accountant: record spends by voice or text in a shared book.
Sarvam Year-End Hackathon, "Save More Money" track.

## Sarvam products used
- Saaras v4 (speech to English text)
- Sarvam-105B (turns text into categorised expenses)

## Run on Windows
    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env            (then paste your key into .env)
    .venv\Scripts\python -m streamlit run app.py

On Mac or Linux use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

## Status
- [x] Day 1: voice or text to reviewed, saved expenses in a shared book

## Coming soon
- One dashboard for investments, net worth, cards and liabilities
