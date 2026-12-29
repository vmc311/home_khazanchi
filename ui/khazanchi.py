"""Ask Khazanchi: what the family's own history says. The family decides."""
import calendar

import pandas as pd
import streamlit as st

from core import lang, kpi, question, sarvam
from core.ledger import rupees
from ui import explore
from ui.common import Book, just_spoken, sarvam_call

KINDS = ["Buy it?", "Where it went", "Cut it?"]


def ask_box(book: Book, key: str) -> str:
    """Speak or type one question. Returns the latest one."""
    audio = st.audio_input("Speak your question", sample_rate=16000, key=f"{key}-audio")
    if just_spoken(audio, key):                                 # one recording is paid for once
        heard = sarvam_call(sarvam.transcribe, audio.getvalue(), book=book)
        if heard and heard.strip():
            st.session_state[f"{key}-text"] = heard.strip()
        elif heard is not None:
            st.warning("I heard no words. Speak again, or type it.")
    text = st.text_input("Or type it", key=f"{key}-text", max_chars=300,
                         placeholder="Swiggy la pona maasam evvalavu?").strip()
    if text and not audio:
        lang.typed(text)
    return text


def fill(book: Book, text: str) -> None:
    """Put what the question said into the form, before the form is drawn."""
    found = question.read(text)
    st.session_state["ask-kind"] = KINDS[2 if found["kind"] == "cut" else 0]
    if found["kind"] == "cut":
        return
    item, price = found["item"], found["price"]
    context = {"categories": book.categories("expense"), "accounts": [], "members": book.members}
    read = sarvam_call(sarvam.parse_expenses, text, book.today, book=book, **context)
    if read and read.intent == "ask" and read.item:             # "onnara latcham" needs Sarvam
        item, price = read.item, (read.rows[0].get("amount") if read.rows else 0) or price
    st.session_state["ask-what"] = item
    st.session_state["ask-price"] = int(min(price, 9_999_999))
    if found["month"]:
        st.session_state["ask-month"] = found["month"]


def screen(book: Book) -> None:
    st.subheader("Can we buy it?")
    q = ask_box(book, "khz")
    if q and st.session_state.get("khz-done") != q:
        st.session_state["khz-done"] = q
        st.session_state["khz-form"] = (question.read(q)["kind"] == "cut"
                                        or explore.read(book, "khz", q)["status"] == "buy")
        if st.session_state["khz-form"]:
            fill(book, q)
    if q and not st.session_state.get("khz-form") and explore.reply(book, "khz", q) != "other":
        return
    if q and st.session_state.get("khz-form") and not st.session_state.get("ask-price"):
        st.info("Tell me the price too, or enter it below.")
    n = kpi.numbers(book)
    kind = st.segmented_control("Question", KINDS, key="ask-kind",
                                label_visibility="collapsed") or KINDS[0]
    if kind == KINDS[0]:
        buy(book, n)
    elif kind == KINDS[1]:
        spent = book.expenses[book.expenses.spent_on.str[:7].isin(n["out"])]
        top = spent.groupby("category").amount.sum().astype(float).nlargest(6)
        if top.empty:
            st.info("Add a few months of spends first.")
            return
        st.metric("Spent in the past months", rupees(round(sum(n["out"].values()))))
        st.bar_chart(top, horizontal=True)
        st.write(f"The largest is {top.index[0]}, {rupees(round(top.iloc[0]))}.")
    else:
        spent = book.expenses[book.expenses.spent_on.str[:7].isin(n["out"])]
        flex = spent[~spent.category.isin(kpi.NEEDS)].groupby("category").amount.sum().astype(float)
        if flex.empty:
            st.info("Add a few months of spends first.")
            return
        name = st.selectbox("Spend", list(flex.sort_values(ascending=False).index))
        cut = st.slider("Cut by (%)", 5, 50, 20, step=5)
        keep = flex[name] / len(n["out"]) * cut / 100
        st.metric("Could keep in a year", rupees(round(keep * 12)))
        st.write(f"About {rupees(round(keep))} a month. Your choice whether it is worth it.")


def buy(book: Book, n: dict) -> None:
    what = st.text_input("What do you want to buy?", placeholder="Google Pixel 10a", key="ask-what")
    price = st.number_input("Price (₹)", 0, 9_999_999, step=1000, key="ask-price")
    st.session_state.setdefault("ask-month", book.today.month)
    start = st.selectbox("Asking in", range(1, 13), 
                         format_func=lambda m: calendar.month_name[m], key="ask-month")
    if not price:
        return
    if not any(n["in"].values()):
        st.info("Add your income and a few months of spends, then ask again.")
        return
    path, good = kpi.timing(n, start, price)
    name = what.strip() or "it"
    if good == 0:
        view = f"{what.strip() or 'This'} fits now"
    elif good is not None:
        view = f"Waiting until {calendar.month_name[path[good][0]]} is easier"
    else:
        view = f"{name} does not fit in the next six months"
    with st.container(border=True):
        st.markdown(f"### {view}")
        st.metric("Money in hand after buying now", rupees(round(n["liquid"] - price)))
        if n["needs"]:
            st.write(f"Emergency cover would go from {n['liquid'] / n['needs']:.1f} to "
                     f"{max(n['liquid'] - price, 0) / n['needs']:.1f} months.")
        heavy = {int(m[5:]): v for m, v in n["big"].items()}
        for k in range(4):
            m = (start - 1 + k) % 12 + 1
            if m in heavy:
                st.write(f"Last year, {calendar.month_name[m]} cost {rupees(round(heavy[m]))} more than usual.")
        st.caption("This goes by today's money and the same months last year. The choice is yours.")
    st.markdown("**Spare money after buying, month by month**")
    st.bar_chart(pd.DataFrame({"Spare (₹)": [v for _, v in path]},
                              index=[f"{i + 1}. {calendar.month_abbr[m]}" for i, (m, _) in enumerate(path)]))
