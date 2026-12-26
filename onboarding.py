"""The setup form. It comes after the first saved expense, never before it."""
import io

import streamlit as st
from PIL import Image, ImageOps

import config
from core import db, home, store


def small_photo(data: bytes) -> bytes:
    """Shrink the photo. Saving it again also removes its location data."""
    picture = Image.open(io.BytesIO(data))
    picture = ImageOps.exif_transpose(picture).convert("RGB")
    picture.thumbnail((900, 900))
    out = io.BytesIO()
    picture.save(out, "JPEG", quality=82)
    return out.getvalue()


def form(path: str, profile: dict | None) -> None:
    p = profile or {}
    goal = p.get("goal") or {}
    with st.form("setup"):
        space = st.text_input("Name this book", p.get("space", config.SPACE_NAME))
        names = st.text_input("Who adds expenses? (put a comma between names)",
                              ", ".join(p.get("members", config.MEMBERS)))
        name = st.text_input("What is your one goal?", goal.get("name", "School fund"))
        target = st.number_input("Amount you need (₹)", 0, value=int(goal.get("target", 0)),
                                 step=1000)
        saved = st.number_input("Saved before you started here (₹)", 0,
                                value=int(goal.get("saved", 0)), step=1000)
        months = st.number_input("In how many months?", 1, 120, int(goal.get("months", 12)))
        cut = st.radio("How much lower should your weekly range go?", [10, 15, 25],
                       index=[10, 15, 25].index(p["cut"]) if p.get("cut") in (10, 15, 25) else 1,
                       format_func=lambda v: f"{v}%", horizontal=True)
        moment = st.text_input("After what do you want to log each day?",
                               p.get("moment", "After dinner"))
        photo = st.file_uploader("Photo for your goal (optional)", type=["jpg", "jpeg", "png"])
        done = st.form_submit_button("Save", type="primary")
    if not done:
        return
    members = list(dict.fromkeys(n.strip() for n in names.split(",") if n.strip()))
    if not members:
        st.error("Add at least one name.")
        return
    if home.LONG_NUMBER.search(names) or home.LONG_NUMBER.search(name):
        st.error("Use names without long numbers.")
        return
    # a changed goal or an amount saved means that they want one, so never drop it silently
    wants_goal = target > 0 or saved > 0 or bool(goal) or name.strip() not in ("", "School fund")
    if wants_goal and target <= saved:
        st.error("The amount you need must be more than the amount you saved.")
        return
    if photo:
        try:
            db.save_photo(small_photo(photo.getvalue()), path)
        except Exception:
            st.error("This photo cannot be opened. Try a JPG or PNG file.")
            return
    store.save_profile({
        **p, "space": space.strip() or config.SPACE_NAME, "members": members, "cut": cut,
        "moment": moment.strip(),
        # a family can change its names before it chooses a goal
        **({"goal": {"name": name.strip() or "Our goal", "target": target, "saved": saved,
                     "months": int(months)}} if wants_goal else {}),
    }, path)
    st.session_state.flash = "Setup is saved."
    st.rerun()
