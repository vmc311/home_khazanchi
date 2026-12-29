from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv

import config
from core import books, db, demo
from ui import (deals, draw_deals, entries, goal, guide, hub, khazanchi, live, log, more, signals, theme,
                welcome)
from ui.common import DEMO, OWN, PAGES, Book, forget, go, place

load_dotenv()
state = st.session_state
now = datetime.now(ZoneInfo("Asia/Kolkata"))
today = now.date()
st.set_page_config(page_title=config.APP_NAME, page_icon="🪙")
theme.apply()

token = st.query_params.get("book")
if not books.valid_token(token):
    token = books.new_token()
    st.query_params["book"] = token

is_demo = state.setdefault("view", OWN) == DEMO
path = books.path_for(token, is_demo)
if is_demo and not Path(path).exists():
    demo.build(path, today)
if state.get("open_path") != path:          # leave nothing behind from the other book
    forget()
    state.open_path = path
    state.goto = "Log" if is_demo else "Home"       # the demo starts with the voice

if state.get("ran") != (path, today):       # rent, EMIs and other entries that are due
    if added := db.run_recurring(today, path):
        state.flash = f"Added {added} recurring {'entry' if added == 1 else 'entries'}."
    state.ran = (path, today)
if message := state.pop("flash", None):
    st.toast(message)

book = Book(path, token, today, is_demo, now.hour)
if welcome.needed(book):                    # a new family starts with a talk, without tabs
    st.title(config.APP_NAME)
    st.html(signals.POWERED)
    welcome.screen(book)
    st.stop()

if state.get("goto") == "Home" and book.entries.empty:
    state.goto = "Log"                      # an empty dashboard helps nobody
if goto := state.pop("goto", None):
    state.page = goto if goto in PAGES else None      # More is behind the icon, not in the bar
    state.last_page, before = goto, state.get("last_page")
else:
    before = state.get("last_page")

with st.container(key="line-top"):
    name, ask_, icon = st.columns([1, 0.16, 0.16], vertical_alignment="center")
    name.title(config.APP_NAME, anchor=False)
    name.html(signals.POWERED)
    if ask_.button("How to use", icon=":material/help:", key="help", help="How to use"):
        guide.show()
    if icon.button("Your home", icon=":material/account_circle:", key="profile",
                   help="Your home: names, goal, reminders and settings"):
        state.live = False
        go("Log" if state.last_page == "More" else "More")

page = st.segmented_control("Pages", list(PAGES), key="page", label_visibility="collapsed",
                            format_func=lambda p: f":material/{PAGES[p][0]}: {PAGES[p][1]}")
page = page or state.get("last_page", "Home")         # a tap on the open tab keeps it open
with st.container():                        # always here, so nothing below it moves and is redrawn
    if before != page:
        theme.scroll_up(page)
        if not goto:                    # a tap on another tab closes the live scenarios
            state.live = False
state.last_page = page
sure = [m for m in deals.waiting(book) if m.yearly]      # the same count as on the Deals page
st.html(draw_deals.count_on_tab(0 if page == "Deals" else len(sure)))

if is_demo:
    with st.container(key="line-demo", horizontal=True, vertical_alignment="center"):
        st.caption("A made-up family")
        if st.button("Leave the demo", key="leave-demo"):
            state.view, state.live = OWN, False
            st.rerun()
else:
    st.empty()                          # the same number of parts above the page, demo or not

st.html("""<style>
h1{font-size:2rem!important}
h2,h3{font-size:1.35rem!important;margin-top:.75rem!important}
[data-testid=stMetricLabel] p{font-size:1rem!important}
[data-testid=stMetricValue]{font-size:2rem!important;font-weight:700!important}
[data-testid=stMarkdownContainer] p{line-height:1.5}
</style>""")
SCREENS = {"Home": hub.HOME, "Plan": hub.PLAN, "Log": log, "Entries": hub.TRACK,
           "Review": hub.IMPROVE, "Ask": khazanchi, "Goal": goal, "Deals": deals,
           "More": more, "Live": live}
now_open = "Live" if state.get("live") and is_demo else page
with place(SCREENS, now_open, "screen"):
    if now_open == "Log" and not is_demo and book.entries.empty:
        st.caption(config.TAGLINE)
    SCREENS[now_open].screen(book)
