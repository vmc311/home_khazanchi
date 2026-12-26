from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv

import config
from core import books, db, demo
from ui import entries, goal, live, log, more, review, theme, welcome
from ui.common import PAGES, Book, forget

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

st.title(config.APP_NAME)
view = st.segmented_control("Book", ["My book", "Demo family"], default="My book",
                            key="view", label_visibility="collapsed") or "My book"
is_demo = view == "Demo family"
path = books.path_for(token, is_demo)
if is_demo and not Path(path).exists():
    demo.build(path, today)
if state.get("open_path") != path:          # leave nothing behind from the other book
    forget()
    state.open_path = path
    state.goto = "Entries" if is_demo else "Log"

if state.get("ran") != (path, today):       # rent, EMIs and other entries that are due
    if added := db.run_recurring(today, path):
        state.flash = f"Added {added} recurring {'entry' if added == 1 else 'entries'}."
    state.ran = (path, today)
if message := state.pop("flash", None):
    st.toast(message)

book = Book(path, token, today, is_demo, now.hour)
if welcome.needed(book):                    # a new family starts with a talk, without tabs
    welcome.screen(book)
    st.stop()

if goto := state.pop("goto", None):
    state.page = goto
page = st.segmented_control("Pages", list(PAGES), key="page", label_visibility="collapsed",
                            format_func=lambda p: f":material/{PAGES[p]}: "
                                                  f"{'Save' if p == 'Goal' else p}")
page = page or state.get("last_page", "Log")          # a tap on the open tab keeps it open
with st.container():                        # always here, so nothing below it moves and is redrawn
    if state.get("last_page") != page:
        theme.scroll_up(page)
state.last_page = page

if is_demo:
    st.caption("Demo book. Every name and amount is made up.")
elif book.entries.empty and page == "Log":
    st.caption(config.TAGLINE)

if state.get("live") and is_demo:
    live.screen(book)
    st.stop()
if is_demo and page == "Log" and st.button("See live scenarios", icon=":material/bolt:",
                                           width="stretch"):
    state.live = True
    st.rerun()

{"Log": log, "Entries": entries, "Review": review, "Goal": goal, "More": more}[page].screen(book)
