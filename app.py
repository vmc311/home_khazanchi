import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import config
import onboarding
from core import db, demo, plan, sarvam, store

load_dotenv()
today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

st.set_page_config(page_title=config.APP_NAME)
st.title(config.APP_NAME)
st.caption(config.TAGLINE)

book = st.sidebar.selectbox("Books", ["My books", *demo.BOOKS])
if book == "My books":
    path = db.PATH
elif st.session_state.get("book") != book or st.sidebar.button("Reset demo"):
    path = demo.build(book, today)
else:
    path = demo.BOOKS[book][0]
if st.session_state.get("book") != book:
    st.session_state.pop("pending", None)
    st.session_state.book = book

profile = store.load_profile(path)
if profile is None:
    onboarding.run(path)
    st.stop()

viewer = st.sidebar.selectbox("Who are you?", profile["members"])
st.sidebar.write(f"**{profile['space']}**")
if book != "My books":
    st.info("Demo books with made-up data.")
st.sidebar.subheader("Coming soon")
for item in config.COMING_SOON:
    st.sidebar.caption(item)

df = db.load(viewer, path)
s = plan.summary(profile, df, today)
goal = profile["goal"]

st.success(f"**Next step:** {plan.next_step(df, s, profile, today)}")
a, b, c = st.columns(3)
a.metric("Left to spend this month", f"₹{s['left']:,.0f}")
b.metric(f"{profile['focus']} so far", f"₹{s['focus_now']:,.0f}",
         f"target ₹{s['focus_target']:,.0f}", delta_color="off")
c.metric(f"Save monthly: {goal['name']}", f"₹{s['save']:,.0f}")
st.progress(min(goal["saved"] / goal["target"], 1.0),
            text=f"{goal['name']}: ₹{goal['saved']:,.0f} of ₹{goal['target']:,.0f}")

with st.expander("How were these numbers worked out?"):
    st.write(f"Left to spend = income ₹{profile['income']:,.0f} − fixed ₹{profile['fixed']:,.0f} "
             f"− goal ₹{s['save']:,.0f} − spent ₹{s['spent']:,.0f}")
    source = "your estimate" if s["base_is_estimate"] else "last month's spend"
    st.write(f"{profile['focus']} target = {source} ₹{s['focus_base']:,.0f} less {profile['cut']}%")
    st.write("Rent, EMI and salaries are counted in fixed costs, so they are not counted twice. "
             "Other people's private spends are not included in what you see.")

fuel = plan.month_total(df, plan.last_month(today), "Fuel")
if fuel >= 3000:
    waived, paid = plan.fuel_card(fuel)
    with st.expander("Idea: save on fuel"):
        st.write(f"You spent ₹{fuel:,.0f} on fuel last month. If that is at BPCL pumps, the "
                 f"BPCL SBI Card Octane could return about ₹{paid:,} a month after its annual fee "
                 f"(₹{waived:,} if the fee is waived).")
        st.caption("Assumes the card bill is paid in full. Check current terms. We earn no commission.")

if book == "My books" and len(df) < 10:
    with st.expander("Your first week", expanded=True):
        days = df.spent_on.nunique()
        for done, label in [(len(df) > 0, "Add your first expense"),
                            (days >= 3, "Log spends on 3 different days"),
                            (len(df) >= 10, "Reach 10 expenses for your first real picture")]:
            st.write(("✅ " if done else "⬜ ") + label)

st.subheader("Add an expense")
# changing this number gives fresh, empty inputs after a save
form = st.session_state.setdefault("form", 0)
audio = st.audio_input("Record (under 30 seconds)", key=f"audio{form}")
typed = st.text_input(
    "Or type it", placeholder="250 auto and 600 dinner yesterday", key=f"typed{form}"
)

if st.button("Read my expense", type="primary"):
    st.session_state.pop("pending", None)
    try:
        if audio:
            data = audio.getvalue()
            key = hashlib.sha256(data).hexdigest()
            # cache transcripts so reruns do not spend credits twice
            text = st.session_state.get(key) or sarvam.transcribe(data)
            st.session_state[key] = text
            source = "voice"
        else:
            text, source = typed.strip(), "text"
        if text:
            st.session_state.pending = sarvam.parse_expenses(text, today)
            st.session_state.heard = text
            st.session_state.source = source
        else:
            st.warning("Record or type an expense first.")
    except Exception as exc:
        st.error(f"Sarvam call failed: {exc}")

if "pending" in st.session_state:
    st.write(f"Heard: *{st.session_state.heard}*")
    if st.session_state.pending:
        default = config.LEDGERS[1 if profile["kind"] == "Clinic" else 0]
        rows = [{**r, "ledger": default} for r in st.session_state.pending]
        edited = st.data_editor(
            pd.DataFrame(rows),
            column_config={
                "category": st.column_config.SelectboxColumn(
                    options=config.CATEGORIES, required=True
                ),
                "ledger": st.column_config.SelectboxColumn(
                    options=config.LEDGERS, required=True
                ),
            },
            hide_index=True,
        )
        paid_by = st.selectbox(
            "Paid by", profile["members"], index=profile["members"].index(viewer)
        )
        private = st.checkbox("Private: only the payer sees this")
        if st.button("Save"):
            good = edited[edited.amount > 0].to_dict("records")
            db.add(good, st.session_state.source, paid_by, private, path)
            del st.session_state.pending
            st.session_state.form += 1
            st.rerun()
    else:
        st.info("No amount found. Try again with the amount.")

if not df.empty:
    st.subheader(f"This month: ₹{plan.month_total(df, today.strftime('%Y-%m')):,.0f}")
    month = df[df.spent_on.str.startswith(today.strftime("%Y-%m"))]
    if not month.empty:
        st.bar_chart(month.groupby("category").amount.sum())
    st.dataframe(df.drop(columns=["id", "private"]), hide_index=True)

with st.expander("How it works"):
    st.write("1. Saaras v4 turns your speech into English text.\n"
             "2. Sarvam-105B picks out amount, category, shop and date.\n"
             "3. You check and save. Nothing is stored before that.\n"
             "4. Python does all the sums.")
