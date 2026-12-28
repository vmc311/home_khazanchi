"""Ask Khazanchi: what the family's own history says. The family decides."""
import calendar
import hashlib

import pandas as pd
import streamlit as st

from core import lang, kpi, ledger, question, sarvam
from core.ledger import rupees
from ui.common import Book, just_spoken, sarvam_call

KINDS = ["Can we buy it?", "Where did it go?", "What if we cut?"]


def ask_box(book: Book, key: str) -> str:
    """Speak or type one question. Returns the latest one."""
    audio = st.audio_input("Speak your question", sample_rate=16000, key=f"{key}-audio")
    just_spoken(audio, key)
    if audio:
        data = audio.getvalue()
        mark = hashlib.sha256(data).hexdigest()
        if st.session_state.get(f"{key}-mark") != mark:        # one recording is paid for once
            if heard := sarvam_call(sarvam.transcribe, data, book=book):
                st.session_state[f"{key}-mark"] = mark
                st.session_state[f"{key}-text"] = heard
    text = st.text_input("Or type it", key=f"{key}-text",
                         placeholder="How much did we spend on food in October?").strip()
    if text and not audio:
        lang.typed(text)
    return text


def fill(found: dict) -> None:
    """Put what the question said into the form, before the form is drawn."""
    st.session_state["ask-kind"] = KINDS[{"buy": 0, "spend": 1, "cut": 2}[found["kind"]]]
    if found["kind"] == "buy":
        st.session_state["ask-what"] = found["item"]
        st.session_state["ask-price"] = min(found["price"], 9_999_999)
        if found["month"]:
            st.session_state["ask-month"] = found["month"]


def answer(book: Book, found: dict) -> None:
    """A small dashboard for one question about spending."""
    name, month = found["category"], found["month"]
    rows = book.expenses[book.expenses.category == name] if name else book.expenses
    months = rows.spent_on.str[:7]
    by = rows.groupby(months).amount.sum().astype(float).sort_index().tail(12)
    if by.empty:
        st.info("I found no spends for that yet.")
        return
    wanted = next((m for m in reversed(by.index) if int(m[5:]) == month), None) if month else by.index[-1]
    if not wanted:
        st.info(f"I have nothing for {calendar.month_name[month]}.")
        return
    label = f"{name or 'All spending'}, {calendar.month_name[int(wanted[5:])]} {wanted[:4]}"
    usual = float(by.drop(wanted).mean()) if len(by) > 1 else 0.0
    st.metric(label, ledger.rupees(round(by[wanted])),
              f"{ledger.rupees(round(by[wanted] - usual))} against a usual month" if usual else None,
              delta_color="inverse")
    st.bar_chart(by)
    top = rows[(months == wanted) & (rows.merchant != "")].groupby("merchant").amount.sum().nlargest(3)
    for shop, value in top.items():
        st.write(f"{shop}: {ledger.rupees(round(float(value)))}")
    if usual and by[wanted] > usual:
        st.info(f"Suggestion: bring this back to {ledger.rupees(round(usual))} to keep about "
                f"{ledger.rupees(round(by[wanted] - usual))} a month.")


def screen(book: Book) -> None:
    st.subheader("Ask Khazanchi")
    q = ask_box(book, "khz")
    if q and st.session_state.get("khz-done") != q:
        st.session_state["khz-done"] = q
        fill(question.read(q))
    if q:
        found = question.read(q)
        if found["kind"] == "spend":
            answer(book, found)
        elif found["kind"] == "buy" and not found["price"]:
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
