"""Ask Khazanchi: what the family's own history says. The family decides."""
import calendar

import pandas as pd
import streamlit as st

from core import kpi
from core.ledger import rupees
from ui.common import Book

KINDS = ["Can we buy it?", "Where did it go?", "What if we cut?"]


def screen(book: Book) -> None:
    st.subheader("Ask Khazanchi")
    n = kpi.numbers(book)
    kind = st.segmented_control("Question", KINDS, default=KINDS[0], key="ask-kind",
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
    what = st.text_input("What do you want to buy?", placeholder="Google Pixel 10a")
    price = st.number_input("Price (₹)", 0, 9_999_999, step=1000)
    start = st.selectbox("Asking in", range(1, 13), index=book.today.month - 1,
                         format_func=lambda m: calendar.month_name[m])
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
