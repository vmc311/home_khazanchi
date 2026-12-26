import hashlib
import os
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import config
import onboarding
from core import books, db, demo, plan, reminder, review, sarvam, speech, store

load_dotenv()
today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
state = st.session_state
DEMO_AUDIO = Path(__file__).parent / "assets" / "audio"

st.set_page_config(page_title=config.APP_NAME, page_icon="🪙")


# ---- which book ----

token = st.query_params.get("book")
if not books.valid_token(token):
    token = books.new_token()
    st.query_params["book"] = token

st.title(config.APP_NAME)
view = st.segmented_control("Book", ["My book", "Demo family"], default="My book",
                            key="view", label_visibility="collapsed") or "My book"
is_demo = view == "Demo family"
path = books.path_for(token, is_demo)
if is_demo and not Path(path).exists():
    demo.build(path, today)
if state.get("open_path") != path:          # leave nothing behind from the other book
    for key in ("pending", "after_save", "undo", "nudge", "flash"):
        state.pop(key, None)
    state.open_path = path

profile = store.load_profile(path)
members = (profile or {}).get("members") or config.MEMBERS
df = db.load(path)
quiet = db.quiet_days(path)
moves = db.goal_moves(path)


# ---- helpers ----

def sarvam_call(work, *args):
    """Run one Sarvam request. Show a plain message if it cannot run."""
    if state.get("calls", 0) >= config.CALL_LIMIT:
        st.warning("This visit has used all its Sarvam calls. You can still type in the table.")
        return None
    if not os.environ.get("SARVAM_API_KEY"):
        st.error("The Sarvam key is missing. Put it in the .env file.")
        return None
    state.calls = state.get("calls", 0) + 1
    try:
        return work(*args)
    except Exception as exc:
        print("Sarvam call failed:", repr(exc))        # full detail stays in the server log
        st.error("Sarvam did not answer. Try again, or fill in the table by hand.")
    return None


def voice_button(label: str, script: str, key: str) -> None:
    """Speak only after a tap, because other people may be in the room."""
    name = hashlib.sha256(f"{config.TTS_MODEL}{config.TTS_VOICE}{script}".encode()).hexdigest()
    ready = DEMO_AUDIO / f"{name[:24]}.mp3"
    if st.button(label, key=key, icon=":material/volume_up:"):
        if name not in state:
            sound = ready.read_bytes() if ready.exists() else sarvam_call(sarvam.speak, script)
            if sound:
                state[name] = sound
        if name in state:
            st.audio(state[name], format="audio/mp3", autoplay=True)
        else:
            st.caption("You can read the review on the screen.")


def start_check(result, heard: str, source: str) -> None:
    state.pending = result.rows if result else []
    state.status = result.status if result else "failed"
    state.heard, state.source = heard, source


EMPTY = {"spent_on": today.isoformat(), "amount": None, "category": "Other",
         "merchant": "", "note": "", "fee": None}
COLUMNS = {
    "amount": st.column_config.NumberColumn("Amount ₹", min_value=0.01, max_value=9_999_999.0),
    "category": st.column_config.SelectboxColumn("Category", options=config.CATEGORIES,
                                                 required=True),
    "merchant": st.column_config.TextColumn("Shop"),
    "spent_on": st.column_config.DateColumn("Date", max_value=today),
    "fee": st.column_config.NumberColumn("Delivery fee ₹", min_value=0.0),
    "note": st.column_config.TextColumn("Note"),
}


def check_and_save(who: str) -> None:
    """The user sees and corrects every row before the book changes."""
    if state.heard:
        st.text(f"Heard: {state.heard}")
    if state.status == "none":
        st.info("I found no paid expense in that. Say the amount, or fill in the row.")
    elif state.status == "failed":
        st.warning("I could not read the reply. Fill in the row by hand, or try again.")
    table = pd.DataFrame(state.pending or [EMPTY])
    table["spent_on"] = pd.to_datetime(table.spent_on).dt.date
    table["amount"] = table.amount.astype(float)
    table["fee"] = table.fee.astype(float)
    edited = st.data_editor(table, column_config=COLUMNS, column_order=list(COLUMNS),
                            hide_index=True, num_rows="dynamic", key=f"edit{state.form}")
    left, right = st.columns(2)
    save = left.button("Save", type="primary", width="stretch")
    cancel = right.button("Cancel", width="stretch")
    if save:
        rows = []
        for r in edited.to_dict("records"):
            if pd.isna(r["amount"]) or r["amount"] <= 0:
                continue
            fee = r.get("fee")
            day = r.get("spent_on")
            rows.append({
                "spent_on": (today if pd.isna(day) else min(day, today)).isoformat(),
                "amount": round(float(r["amount"]), 2),
                "category": r["category"] if r.get("category") in config.CATEGORIES else "Other",
                "merchant": str(r.get("merchant") or "").strip(),
                "note": str(r.get("note") or "").strip(),
                "fee": None if pd.isna(fee) or not 0 < fee <= r["amount"] else float(fee),
            })
        if not rows:
            st.error("Add an amount first.")
            return
        welcome = review.missed_days(df, quiet, today) > 0
        ids = db.add(rows, state.source, who, path)
        new = db.load(path)
        state.after_save = {"rows": rows, "fact": review.fact_after_save(new, ids, today),
                            "welcome": welcome}
        orders, total = review.delivery_orders(new, today)
        tagged = review.tag(new)
        ordered = tagged[tagged.id.isin(ids)].group.isin(config.DELIVERY).any()
        if ordered and orders >= review.NUDGE_AT and not db.nudged_recently(
                "delivery", today, path):
            state.nudge = {"id": db.add_nudge("delivery", today, path),
                           "orders": orders, "total": total}
        del state.pending
        state.form += 1
        st.rerun()
    if cancel:
        del state.pending
        state.form += 1
        st.rerun()


# ---- screens ----

def log_screen() -> None:
    state.setdefault("form", 0)
    who = members[0]
    if len(members) > 1:
        who = st.segmented_control("Who paid?", members, default=members[0],
                                   key=f"who{hash(tuple(members))}") or members[0]

    if review.missed_days(df, quiet, today) and "after_save" not in state:
        st.info("Welcome back. Tell me what you remember. A rough amount is okay.")

    if done := state.get("after_save"):
        items = ", ".join(f"{r['merchant'] or r['category']} ₹{r['amount']:,.0f}"
                          for r in done["rows"])
        st.text(f"✅ {'Welcome back. ' if done['welcome'] else ''}Saved: {items}")
        if done["fact"]:
            st.info(done["fact"])
        voice_button("Hear it in Tamil", speech.saved_script(done["rows"]), "hear_saved")

    if nudge := state.get("nudge"):
        with st.container(border=True):
            st.write(f"**{nudge['orders']} delivery orders in 7 days, "
                     f"₹{nudge['total']:,.0f} in total.** Can you join the next two into one?")
            yes, no = st.columns(2)
            for column, label in ((yes, "Yes, I will try"), (no, "Not now")):
                if column.button(label, width="stretch"):
                    db.answer_nudge(nudge["id"], label, path)
                    del state.nudge
                    st.rerun()

    if "pending" in state:
        check_and_save(who)
        return

    st.subheader("What did you spend today?")
    audio = st.audio_input("Tap, speak, then tap again. Up to 30 seconds.",
                           sample_rate=16000, key=f"audio{state.form}")
    typed = st.text_input("Or type it", placeholder="auto ku 80, Swiggy la 450",
                          key=f"typed{state.form}")
    if st.button("Read my expenses", type="primary", width="stretch"):
        heard, source = typed.strip(), "text"
        if audio:
            data, source = audio.getvalue(), "voice"
            key = hashlib.sha256(data).hexdigest()      # one recording is paid for once
            if key not in state:
                if text := sarvam_call(sarvam.transcribe, data):
                    state[key] = text
            heard = state.get(key, "")
        if heard:
            start_check(sarvam_call(sarvam.parse_expenses, heard, today), heard, source)
            st.rerun()
        elif not audio:
            st.warning("Speak or type an expense first.")

    a, b = st.columns(2)
    if today.isoformat() not in set(df.spent_on) | quiet:
        if a.button("No spend today", width="stretch"):
            db.add_quiet_day(today, who, path)
            state.pop("after_save", None)
            st.rerun()
    if b.button("Fill in by hand", width="stretch"):
        start_check(sarvam.ParseResult([], "ok"), "", "text")
        st.rerun()

    with st.expander("Add a bill photo"):
        photo = st.file_uploader("Photo of one bill", type=["jpg", "jpeg", "png"],
                                 key=f"bill{state.form}")
        if photo and st.button("Read this bill"):
            with st.spinner("Sarvam reads the bill. This can take 30 seconds."):
                result = sarvam_call(sarvam.read_bill, photo.getvalue(), photo.type, today)
            start_check(result, "", "bill")
            st.rerun()

    days = review.days_logged(df, quiet, review.monday_of(today))
    st.progress(days / 7, text=f"This week: {days} of 7 days. Four days make a good week.")

    if profile is None and not df.empty:
        st.info("Good start. Now choose one goal. Open **Settings** below. It takes one minute.")


def review_screen() -> None:
    current = review.monday_of(today)
    latest = review.review_week(today)
    if df.empty and not quiet:
        st.info("Your first review comes on Sunday. Log a few days first.")
        return
    weeks = [w for w in dict.fromkeys([latest, current])
             if review.days_logged(df, quiet, w)] or [current]
    week = weeks[0]
    if len(weeks) > 1:
        week = st.segmented_control(
            "Week", weeks, default=weeks[0], label_visibility="collapsed",
            format_func=lambda w: "This week so far" if w == current and today.weekday() != 6
            else "Sunday review") or weeks[0]
    running = week == current and today.weekday() != 6

    previous = db.load_step(week - timedelta(days=7), path)
    facts = review.facts(df, week, profile or {}, quiet, moves, previous)
    choices = review.steps(facts)
    chosen = db.load_step(week, path)
    if chosen:
        facts["step"] = next((s for s in choices if s["group"] == chosen["group"]), facts["step"])

    end = week + timedelta(days=6)
    st.subheader(f"{week:%d %b} to {end:%d %b}")
    if running:
        st.caption("This week is not finished. The full review comes on Sunday.")
    elif facts["partial"]:
        st.caption(f"This review is partial. You logged {facts['days']} of 7 days.")

    script = speech.review_script(facts)
    if not running:
        voice_button("Listen in Tamil", script, "hear_review")

    st.success(f"**Win.** {speech.win_text(facts['win'])}")
    if facts["last_step"] and not running:
        st.info(speech.last_step_text(facts["last_step"]))

    st.markdown("#### Where money leaked")
    if not facts["leaks"]:
        st.write("No large leak this week.")
    for leak in facts["leaks"]:
        with st.container(border=True):
            st.write(f"**{leak['group']}: ₹{leak['amount']:,}**")
            st.caption(speech.leak_text(leak))

    if choices and not running:
        st.markdown("#### One step for next week")
        pick = st.radio("Choose together", choices, format_func=speech.step_text,
                        index=choices.index(facts["step"]))
        if st.button("Keep this step", type="primary"):
            facts["step"] = pick
            db.save_review(week, facts, speech.review_script(facts), path)
            st.rerun()
        if chosen:
            st.caption(f"Saved: {chosen['group']}. The next review checks it.")

    if facts["range"]:
        low, high = facts["range"]["low"], facts["range"]["high"]
        st.markdown("#### Weekly range")
        st.write(f"₹{low:,} to ₹{high:,} for delivery, cabs, eating out, shopping and fun. "
                 f"This week: about ₹{round(facts['group_total'], -2):,}.")
        st.caption("Money you do not spend can go to your goal.")
    with st.expander("How does the app work this out?"):
        st.write("- **Usual** is the middle value of your last four weeks.\n"
                 "- A **leak** is ₹100 and 20% more than usual, or three or more orders in a week.\n"
                 "- Rent, health, baby and school costs are never leaks.\n"
                 "- A leak is money to look at. It is not a saving yet.\n"
                 "- Python does all the sums. Sarvam only hears, reads and speaks.")
        st.text(script)


def goal_screen() -> None:
    if not (profile and profile.get("goal")):
        st.info("Choose one goal in **Settings**. You can add a photo.")
        return
    goal = profile["goal"]
    if photo := db.load_photo(path):
        st.image(photo, width="stretch")
    total = plan.goal_total(goal, moves)
    st.subheader(goal["name"])
    st.progress(min(total / goal["target"], 1.0),
                text=f"₹{total:,.0f} of ₹{goal['target']:,.0f}")
    st.write(f"Your plan is ₹{plan.goal_per_month(goal):,.0f} a month.")
    with st.form("aside", clear_on_submit=True):
        amount = st.number_input("I set aside (₹)", 0, 9_999_999, step=100)
        who = st.selectbox("Who?", members)
        if st.form_submit_button("Record it", type="primary") and amount > 0:
            db.add_goal_move(amount, today, who, path)
            st.rerun()
    st.caption("This app does not move money. Move it in your bank app, then record it here.")
    if moves:
        for m in moves[:5]:
            st.text(f"{date.fromisoformat(m['moved_on']):%d %b}  ₹{m['amount']:,.0f}  {m['member']}")
        if st.button("Undo the last one"):
            db.undo_goal_move(path)
            st.rerun()


def book_screen() -> None:
    if (gone := state.get("undo")) and st.button("Undo delete", icon=":material/undo:"):
        db.restore(gone, path)
        del state.undo
        st.rerun()
    if df.empty:
        st.info("Your book is empty.")
        return
    month = df[df.spent_on.str.startswith(today.strftime("%Y-%m"))]
    st.subheader(f"This month: ₹{month.amount.sum():,.0f}")
    if not month.empty:
        st.bar_chart(month.groupby("category").amount.sum().sort_values(ascending=False),
                     horizontal=True, x_label="", y_label="")
    st.dataframe(df[["spent_on", "amount", "merchant", "category", "member", "note", "fee"]],
                 hide_index=True, column_config={
                     **COLUMNS, "spent_on": "Date", "member": "Who", "category": "Category"})
    st.download_button("Download all (CSV)", df.drop(columns="id").to_csv(index=False),
                       "home_khazanchi.csv", "text/csv")

    with st.expander("Correct or delete an expense"):
        rows = df.set_index("id")
        pick = st.selectbox("Expense", rows.index, format_func=lambda i: (
            f"{rows.spent_on[i]}  ₹{rows.amount[i]:,.0f}  {rows.merchant[i] or rows.category[i]}"))
        r = rows.loc[pick]
        options = config.CATEGORIES + ([r.category] if r.category not in config.CATEGORIES else [])
        with st.form(f"change{pick}"):
            amount = st.number_input("Amount (₹)", 0.01, 9_999_999.0,
                                     min(max(float(r.amount), 0.01), 9_999_999.0))
            category = st.selectbox("Category", options, options.index(r.category))
            shop = st.text_input("Shop", r.merchant or "")
            day = st.date_input("Date", date.fromisoformat(r.spent_on), max_value=today,
                                min_value=date(2000, 1, 1))
            note = st.text_input("Note", r.note or "")
            save, delete = st.columns(2)
            if save.form_submit_button("Save the change", type="primary"):
                db.update(int(pick), {"amount": round(amount, 2), "category": category,
                                      "merchant": shop.strip(), "spent_on": day.isoformat(),
                                      "note": note.strip()}, path)
                st.rerun()
            if delete.form_submit_button("Delete"):
                db.soft_delete(int(pick), path)
                state.undo = int(pick)
                st.rerun()


def settings_screen() -> None:
    if is_demo:
        if st.button("Start the demo again"):
            demo.build(path, today)
            for key in ("pending", "after_save", "undo", "nudge"):
                state.pop(key, None)
            st.rerun()
    st.subheader("Your book")
    onboarding.form(path, profile)

    link = st.context.url or ""
    link = f"{link.split('?')[0]}?book={token}" if link else f"?book={token}"
    if not books.is_local() and not is_demo:
        st.subheader("Invite your partner")
        st.write("Send this link. We both see the shared expenses.")
        st.code(link, language=None)
        st.caption("The link works like a key. Anyone who has it can open this book. "
                   "Save it, because you need it to come back. This test host can lose files, "
                   "so download your CSV each week.")

    st.subheader("Reminder")
    moment = (profile or {}).get("moment")
    st.write(f"Pick a time for: {moment.lower()}." if moment else "Pick a time each day.")
    a, b = st.columns(2)
    daily = a.time_input("Each day", time(21, 0))
    sunday = b.time_input("Sunday review", time(19, 0))
    st.download_button("Add to my calendar",
                       reminder.calendar(daily, sunday, today,
                                         "" if books.is_local() or is_demo else link),
                       "khazanchi.ics", "text/calendar")

    st.subheader("Privacy")
    st.write("Sarvam receives your voice, your text and your bill photos to read them. "
             "The app has no login yet, so everyone with this book sees all its expenses.")
    if hidden := db.hidden_count(path):
        st.caption(f"{hidden} private or Business expenses from the older version stay in the "
                   "file, but this version does not show them.")


if message := state.pop("flash", None):
    st.toast(message)
if is_demo:
    st.caption("Demo book. Every name and amount is made up.")
elif df.empty:
    st.caption(config.TAGLINE)

tabs = st.tabs(["Log", "Sunday review", "Goal", "Book", "Settings"])
for tab, screen in zip(tabs, (log_screen, review_screen, goal_screen, book_screen,
                              settings_screen)):
    with tab:
        screen()
