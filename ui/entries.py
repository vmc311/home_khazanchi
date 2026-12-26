"""The book: every entry by day, who spent what, accounts and budgets."""
from datetime import date
from itertools import groupby

import streamlit as st

import config
from core import db, ledger, speech
from ui import parts
from ui.common import Book, entry_fields, go, pair, place, plain
from ui.log import blank
from ui.review import voice_button

state = st.session_state
FIRST = 15                     # about this many rows at first: a slow phone needs time for each one


def details(book: Book, r) -> tuple[str, str, str, str]:
    """Icon, title, amount and small line of one row."""
    names = book.account_names
    source = names.get(r.account_id) if r.account_id == r.account_id and r.account_id else None
    if r.kind == "transfer":
        to = r.to_member or names.get(r.to_account_id, "")
        small = [r.note or "Transfer", r.member]
        return config.ICONS["transfer"], f"{source or 'Account'} to {to}", \
            ledger.rupees(r.amount), " · ".join(filter(None, small))
    title = r.merchant or r.note or r.category
    small = [r.category if r.category != title else "", source, r.member,
             r.note if r.note != title else "", "Automatic" if r.recurring_id else ""]
    sign = "+" if r.kind == "income" else ""
    return config.ICONS.get(r.category, config.PLAIN_ICON), title, sign + ledger.rupees(r.amount), \
        " · ".join(filter(None, small))


@st.dialog("Entry")
def edit(book: Book, row: dict | None = None) -> None:
    """Change, delete or add one entry."""
    new = row is None
    key = f"e{'new' if new else row['id']}-{state.get('edits', 0)}-"
    out = entry_fields(book, row or blank(book, book.members[0]), key)
    if row and row.get("recurring_id"):
        st.caption("A recurring entry made this one. Your change affects this day only.")
    if st.button("Save entry", type="primary", width="stretch"):
        if gap := ledger.missing(out, book.accounts):
            st.error(f"Fill in: {', '.join(gap)}.")
            return
        if new:
            db.add([out], "hand", out["member"], book.path)
            state.month = out["spent_on"][:7]
        else:
            db.update(row["id"], {k: out.get(k) for k in db.COLUMNS}, book.path)
        state.edits = state.get("edits", 0) + 1
        state.flash = "Saved."
        st.rerun()
    if not new and st.button("Delete entry", width="stretch"):
        db.soft_delete(row["id"], book.path)
        state.undo = row["id"]
        state.edits = state.get("edits", 0) + 1
        st.rerun()


def rows(book: Book, entries: list, name: str) -> None:
    """Tap a row to change it."""
    with st.container(key=f"pane-rows-{name}"):
        for r in entries:
            icon, title, amount, small = details(book, r)
            if st.button(f"**{plain(title)}** *{plain(amount)}* :small[{plain(small)}]",
                         key=f"row-{name}-{r.id}", icon=icon, width="stretch"):
                edit(book, r._asdict())


def just_saved(book: Book) -> None:
    done = state.get("after_save")
    if done:
        new = book.entries[book.entries.id.isin(done["ids"])]
        with st.container(key="pane-saved"):
            count = len(done["ids"])
            first = done["rows"][0]
            icon = config.ICONS.get(first["category"] or "transfer", config.PLAIN_ICON)
            total = ledger.rupees(sum(r["amount"] for r in done["rows"]))
            st.html(parts.saved(
                icon, "Welcome back. Saved" if done["welcome"] else "Saved",
                f"{total} · {first['merchant'] or first['category'] or 'Transfer'}" if count == 1
                else f"Saved {count} entries · {total}"))
            if done["fact"]:
                st.write(done["fact"])
            spent = [r for r in done["rows"] if r["kind"] == "expense"]
            if spent:
                voice_button("Hear it in Tamil", speech.saved_script(spent), "hear_saved", book)
            if len(new) and st.button("Undo this save", icon=":material/undo:"):
                for i in done["ids"]:
                    db.soft_delete(i, book.path)
                del state.after_save
                state.pop("nudge", None)
                st.rerun()
            if st.button("Log another", icon=":material/mic:"):
                del state.after_save
                go("Log")
    if nudge := state.get("nudge"):
        with st.container(key="pane-nudge"):
            st.write(f"**{nudge['orders']} delivery orders in 7 days, "
                     f"{ledger.rupees(nudge['total'])} in total.** "
                     "Can you join the next two into one?")
            for label in ("Yes, I will try", "Not now"):
                if st.button(label, width="stretch"):
                    db.answer_nudge(nudge["id"], label, book.path)
                    del state.nudge
                    st.rerun()


def month_bar(book: Book) -> str:
    this = book.today.strftime("%Y-%m")
    month = state.setdefault("month", this)
    with st.container(key="line-month"):
        back, name, ahead = st.columns([1, 4, 1])
        if back.button("", icon=":material/chevron_left:", key="back", help="Month before"):
            state.month = ledger.shift(month, -1)
            st.rerun()
        name.markdown(f"<h2 style='text-align:center'>{date.fromisoformat(month + '-01'):%B %Y}"
                      "</h2>", unsafe_allow_html=True)
        if ahead.button("", icon=":material/chevron_right:", key="ahead", help="Month after",
                        disabled=month >= this):
            state.month = ledger.shift(month, 1)
            st.rerun()
    return month


def days_view(book: Book, month: str) -> None:
    words = st.text_input("Search", placeholder="Shop, note, category or account",
                          key="find", label_visibility="collapsed")
    who, account = "", None
    with st.expander("Filters"):
        who = st.selectbox("Person", ["", *book.members], format_func=lambda m: m or "Everyone",
                           key="by_who")
        account = st.selectbox("Account", [None, *book.account_names], key="by_account",
                               format_func=lambda i: book.account_names.get(i, "All accounts"))
        category = st.selectbox("Category", ["", *book.categories("expense"), *config.INCOME],
                                format_func=lambda c: c or "All categories", key="by_category")
    found = ledger.search(ledger.month_of(book.entries, month), words, who, account, category,
                          book.account_names)
    if found.empty:
        st.info("Nothing matches." if words or who or account or category
                else "No entries in this month. Say what you spent, or add one by hand.")
        return
    clean = found.astype(object).where(found.notna(), None)      # once, not for each day
    more = f"all-{book.path}-{month}"
    days = list(dict.fromkeys(clean.spent_on.iloc[:FIRST]))      # whole days, so each sum is right
    short = clean if state.get(more) else clean[clean.spent_on.isin(days)]
    for day, group in groupby(short.itertuples(index=False), key=lambda r: r.spent_on):
        group = list(group)
        spent = sum(r.amount for r in group if r.kind == "expense")
        st.html(f'<div class="pair" style="padding:12px 4px 0"><strong>'
                f"{date.fromisoformat(day):%A, %d %b}</strong>"
                f"<b>{ledger.rupees(spent) if spent else ''}</b></div>")
        rows(book, group, day)
    if len(short) < len(clean) and st.button(f"Show all {len(clean)} entries", width="stretch"):
        state[more] = True
        st.rerun()


def who_view(book: Book, month: str) -> None:
    spent = ledger.month_of(book.expenses, month)
    table = ledger.who_spent(spent)
    if table.empty:
        st.info("No expenses in this month.")
        return
    total = table.Total.sum()
    with st.container(key="pane-who"):
        st.html("".join(pair(name, table[name].sum(),
                             f"{table[name].sum() / total:.0%} of the family's expenses",
                             table[name].sum() / total)
                        for name in table.columns if name != "Total"))
    st.subheader("By category")
    st.dataframe(table.map(ledger.rupees), width="stretch")
    sent = ledger.month_of(book.entries, month)
    sent = sent[(sent.kind == "transfer") & sent.to_member.notna()]
    if not sent.empty:
        st.subheader("Money sent to each other")
        st.caption("Transfers are not expenses, so the totals do not include them.")
        with st.container(key="pane-sent"):
            st.html("".join(pair(f"{a} to {b}", v) for (a, b), v in
                            sent.groupby(["member", "to_member"]).amount.sum().items()))


@st.dialog("Account")
def account_form(book: Book, account: dict | None = None) -> None:
    a = account or {"name": "", "kind": "bank", "last4": "", "holder": book.members[0],
                    "opening": 0}
    with st.form("account"):
        name = st.text_input("Nickname", a["name"], placeholder="Salary account", max_chars=40)
        kinds = list(config.ACCOUNT_KINDS)
        kind = st.selectbox("Type", kinds, kinds.index(a["kind"]),
                            format_func=config.ACCOUNT_KINDS.get)
        last4 = st.text_input("Last 4 digits (optional)", a["last4"], max_chars=4)
        holders = list(dict.fromkeys([*book.members, "Joint", a["holder"]]))
        holder = st.selectbox("Belongs to", holders, holders.index(a["holder"]))
        opening = st.number_input("Balance before the first entry (₹)", value=float(a["opening"]),
                                  step=100.0, format="%.0f",
                                  help="For a credit card, enter what you owe as a minus amount.")
        st.caption("Never enter a full account number, card number, PIN or password.")
        done = st.form_submit_button("Save account", type="primary")
    if done:
        name = " ".join(name.split())
        others = {x["name"].lower() for x in book.accounts if x["id"] != a.get("id")}
        if not name:
            st.error("Give the account a nickname.")
        elif sum(c.isdigit() for c in name) > 4:
            st.error("Use a nickname, not an account number.")
        elif name.lower() in others:
            st.error("Another account has this nickname.")
        elif last4 and not (len(last4) == 4 and last4.isascii() and last4.isdigit()):
            st.error("Enter the last 4 digits only.")
        else:
            db.save_account({**a, "name": name, "kind": kind, "last4": last4, "holder": holder,
                             "opening": opening}, book.path)
            st.rerun()
    if account and st.button("Delete account"):
        if db.delete_account(account["id"], book.path):
            st.rerun()
        st.error("Entries use this account. Move or delete them first.")


def accounts_view(book: Book) -> None:
    if st.button("Add an account", icon=":material/add:", width="stretch"):
        account_form(book)
    if not book.accounts:
        st.info("Add your bank, card, UPI and cash accounts. Then each entry shows where the "
                "money came from. You can also use the app without accounts.")
        return
    money = ledger.balances(book.entries, book.accounts)
    have = sum(v for v in money.values() if v > 0)
    owe = -sum(v for v in money.values() if v < 0)
    with st.container(key="pane-worth"):
        st.html(f'<small>Together, today</small><div class="split" style="flex-wrap:wrap">{parts.amount(have - owe)}'
                f"{parts.facts([('You have', have), ('You owe', owe)])}</div>")
    with st.container(key="pane-rows-accounts"):
        for a in book.accounts:
            small = " · ".join(filter(None, [config.ACCOUNT_KINDS[a["kind"]], a["holder"]]))
            if st.button(f"**{plain(book.account_names[a['id']])}** "
                         f"*{plain(ledger.rupees(money[a['id']]))}* :small[{plain(small)}]",
                         key=f"account-{a['id']}", width="stretch",
                         icon=config.ICONS[a['kind']]):
                account_form(book, a)
    st.caption("The app works out each balance from your entries. It does not see your bank.")


def budgets_view(book: Book, month: str) -> None:
    budgets = (book.profile or {}).get("budgets", {})
    spent = ledger.month_of(book.expenses, month).groupby("category").amount.sum()
    if budgets:
        with st.container(key="pane-budgets"):
            lines = ""
            for name, limit in sorted(budgets.items(), key=lambda x: -spent.get(x[0], 0) / x[1]):
                now = float(spent.get(name, 0))
                gap = limit - now
                note = (f"{ledger.rupees(gap)} left of {ledger.rupees(limit)}" if gap >= 0
                        else f"{ledger.rupees(-gap)} more than {ledger.rupees(limit)}")
                lines += pair(name, now, note, now / limit)
            st.html(lines)
    else:
        st.info("A budget is optional. Start with one or two categories.")
    with st.expander("Set a budget", expanded=not budgets):
        name = st.selectbox("Category", book.categories("expense"), key="budget_for")
        limit = st.number_input("For one month (₹). Zero removes the budget.", 0, 9_999_999,
                                int(budgets.get(name, 0)), step=500, key=f"budget-{name}")
        if st.button("Save budget", type="primary"):
            left = {k: v for k, v in budgets.items() if k != name}
            book.save_profile(budgets={**left, name: limit} if limit else left)
            st.rerun()


def screen(book: Book) -> None:
    just_saved(book)
    if (gone := state.get("undo")) and st.button("Undo delete", icon=":material/undo:"):
        db.restore(gone, book.path)
        del state.undo
        st.rerun()
    month = month_bar(book)
    sums = ledger.totals(ledger.month_of(book.entries, month))
    limit = sum((book.profile or {}).get("budgets", {}).values())
    count = len(ledger.month_of(book.entries, month))
    level = ""
    if limit:
        inside = ledger.month_of(book.expenses, month)
        inside = float(inside[inside.category.isin(book.profile["budgets"])].amount.sum())
        level = parts.ticks(inside / limit) + parts.ends(
            f"{ledger.rupees(inside)} in your budgets", f"of {ledger.rupees(limit)}")
    st.html(f'<small>Spent this month</small>{parts.amount(sums["expense"])}'
            + level + parts.ends(f"{count} {'entry' if count == 1 else 'entries'}",
                                   f"Received {ledger.rupees(sums['income'])}"))
    if st.button("Add an entry by hand", icon=":material/add:", width="stretch"):
        edit(book)
    views = ["Days", "Who", "Accounts", "Budgets"]
    view = st.segmented_control("View", views, default="Days", key="view_entries",
                                label_visibility="collapsed") or "Days"
    with place(views, view, "view"):
        if view == "Days":
            days_view(book, month)
        elif view == "Who":
            who_view(book, month)
        elif view == "Accounts":
            accounts_view(book)
        else:
            budgets_view(book, month)
    if left := book.days_to_insights:
        st.caption(f"Your review opens after {left} more logged {'day' if left == 1 else 'days'}.")
    elif st.button("See what these entries show", icon=":material/water_drop:", width="stretch"):
        go("Review")
