"""Three short screens shown the first time the books are opened."""
import streamlit as st

import config
from core import store


def run(path: str) -> None:
    step = st.session_state.setdefault("step", 1)
    draft = st.session_state.setdefault("draft", {})
    st.progress(step / 3, text=f"Step {step} of 3")

    with st.form(f"step{step}"):
        if step == 1:
            st.subheader("Namaste! Whose books are these?")
            kind = st.radio("These books are for", ["Household", "Clinic"],
                            index=int(draft.get("kind") == "Clinic"), horizontal=True)
            space = st.text_input("Name these books", draft.get("space", config.SPACE_NAME))
            names = st.text_input("Who will add expenses? (comma separated)",
                                  ", ".join(draft.get("members", config.MEMBERS)))
        elif step == 2:
            st.subheader("Money in, and what is already committed")
            st.caption("Rough figures are fine. They stay in a file on this computer.")
            income = st.number_input("Monthly take-home, or clinic collections (₹)", 0,
                                     value=draft.get("income", 0), step=5000)
            fixed = st.number_input("Fixed monthly costs: rent, EMIs, salaries (₹)", 0,
                                    value=draft.get("fixed", 0), step=1000)
            focus = st.selectbox("Where do you overspend most?",
                                 [c for c in config.CATEGORIES if c not in ("Rent", "EMI", "Salaries")])
            estimate = st.number_input("Roughly how much a month goes there? (₹)", 0,
                                       value=draft.get("focus_estimate", 0), step=500)
        else:
            st.subheader("What are we saving for?")
            goal = st.text_input("Goal", "Emergency fund")
            target = st.number_input("Amount needed (₹)", 0, step=10000)
            saved = st.number_input("Already saved for it (₹)", 0, step=5000)
            months = st.slider("In how many months?", 1, 60, 12)
            cut = st.select_slider("How hard should we cut the overspend?",
                                   [10, 15, 25], 15, format_func=lambda v: f"{v}%")
        done = st.form_submit_button("Finish" if step == 3 else "Next", type="primary")

    if step > 1 and st.button("Back"):
        st.session_state.step -= 1
        st.rerun()
    if not done:
        return

    if step == 1:
        members = list(dict.fromkeys(n.strip() for n in names.split(",") if n.strip()))
        if not members:
            st.error("Add at least one name.")
            return
        draft.update(kind=kind, space=space.strip() or config.SPACE_NAME, members=members)
    elif step == 2:
        if income <= 0:
            st.error("Enter the monthly amount that comes in.")
            return
        draft.update(income=income, fixed=fixed, focus=focus, focus_estimate=estimate)
    else:
        if target <= 0:
            st.error("Enter the amount your goal needs.")
            return
        draft.update(cut=cut, goal={"name": goal, "target": target, "saved": saved, "months": months})
        store.save_profile(draft, path)
        del st.session_state["draft"], st.session_state["step"]
        st.rerun()
    st.session_state.step += 1
    st.rerun()
