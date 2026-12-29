"""One SQLite file holds one family's book."""
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta

import pandas as pd

from config import LEDGER

COLUMNS = ["spent_on", "amount", "category", "merchant", "note", "fee", "member",
           "kind", "account_id", "to_account_id", "to_member"]

BASE = (
    "CREATE TABLE IF NOT EXISTS expenses ("
    "id INTEGER PRIMARY KEY, spent_on TEXT, amount REAL, category TEXT, "
    "merchant TEXT, note TEXT, source TEXT, "
    "member TEXT, ledger TEXT, private INTEGER)",
    "CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, data TEXT)",
)
V1 = (
    "ALTER TABLE expenses ADD COLUMN fee REAL",
    "ALTER TABLE expenses ADD COLUMN updated_at TEXT",
    "ALTER TABLE expenses ADD COLUMN deleted_at TEXT",
    "CREATE TABLE goal_moves (id INTEGER PRIMARY KEY, moved_on TEXT NOT NULL, "
    "amount REAL NOT NULL CHECK (amount > 0), member TEXT NOT NULL, "
    "note TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE reviews (week_start TEXT PRIMARY KEY, facts TEXT NOT NULL, "
    "script_ta TEXT NOT NULL, created_at TEXT NOT NULL)",
    "CREATE TABLE nudges (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, "
    "fired_on TEXT NOT NULL, answer TEXT)",
    "CREATE TABLE quiet_days (day TEXT PRIMARY KEY, member TEXT NOT NULL)",
    "CREATE TABLE photo (id INTEGER PRIMARY KEY CHECK (id = 1), data BLOB NOT NULL)",
)
V2 = (
    "ALTER TABLE expenses ADD COLUMN kind TEXT NOT NULL DEFAULT 'expense'",
    "ALTER TABLE expenses ADD COLUMN account_id INTEGER",
    "ALTER TABLE expenses ADD COLUMN to_account_id INTEGER",
    "ALTER TABLE expenses ADD COLUMN to_member TEXT",
    "ALTER TABLE expenses ADD COLUMN recurring_id INTEGER",
    # one recurring entry on one day, even if both partners open the book together
    "CREATE UNIQUE INDEX one_recurring_a_day ON expenses (recurring_id, spent_on) "
    "WHERE recurring_id IS NOT NULL",
    "CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, "
    "last4 TEXT NOT NULL DEFAULT '', holder TEXT NOT NULL DEFAULT '', "
    "opening REAL NOT NULL DEFAULT 0)",
    "CREATE TABLE recurring (id INTEGER PRIMARY KEY, freq TEXT NOT NULL, day INTEGER, "
    "start TEXT NOT NULL, done_until TEXT, active INTEGER NOT NULL DEFAULT 1, "
    "entry TEXT NOT NULL)",
)
V3 = (
    "CREATE TABLE wishes (id INTEGER PRIMARY KEY, asked_on TEXT NOT NULL, item TEXT NOT NULL, "
    "entry TEXT NOT NULL, answer TEXT)",
    "CREATE TABLE usage (id INTEGER PRIMARY KEY, day TEXT NOT NULL, call TEXT NOT NULL, "
    "ms INTEGER NOT NULL, rupees REAL NOT NULL, detail TEXT NOT NULL)",
)
V4 = (
    "CREATE TABLE facts (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, subject TEXT NOT NULL, "
    "value TEXT NOT NULL, said_on TEXT NOT NULL, UNIQUE (kind, subject))",
    # key names the gap, so the app never asks the same question twice
    "CREATE TABLE questions (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, "
    "asked_on TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', answer TEXT NOT NULL DEFAULT '')",
)
V5 = (
    # low and high are the same when the family gives an exact amount
    "CREATE TABLE holdings (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL, "
    "holder TEXT NOT NULL, low REAL NOT NULL, high REAL NOT NULL, monthly REAL, ends_on TEXT, "
    "said_on TEXT NOT NULL)",
    "CREATE TABLE deal_answers (deal TEXT PRIMARY KEY, answer TEXT NOT NULL, day TEXT NOT NULL)",
)
STEPS = ((*BASE, *V1), V2, V3, V4, V5)       # step n brings the file to version n + 1


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def connect(path: str) -> sqlite3.Connection:
    """Open the book and bring an old file up to date. Old rows are kept."""
    con = sqlite3.connect(path, timeout=10, isolation_level=None)
    if con.execute("PRAGMA user_version").fetchone()[0] < len(STEPS):
        con.execute("BEGIN IMMEDIATE")
        try:
            # read again: another visitor may have updated the file meanwhile
            version = con.execute("PRAGMA user_version").fetchone()[0]
            for statement in (x for step in STEPS[version:] for x in step):
                con.execute(statement)
            con.execute(f"PRAGMA user_version = {len(STEPS)}")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            con.close()
            raise
    return con


def _run(path: str, sql: str, params=()) -> int:
    with closing(connect(path)) as con:
        return con.execute(sql, params).lastrowid


# ---- entries: expenses, income and transfers ----

INSERT = ("INSERT {} INTO expenses (spent_on, amount, category, merchant, note, fee, source, "
          "member, ledger, private, kind, account_id, to_account_id, to_member, recurring_id) "
          "VALUES (?,?,?,?,?,?,?,?,?,0,?,?,?,?,?)")


def _values(r: dict, source: str, member: str, recurring: int | None = None) -> tuple:
    return (r["spent_on"], r["amount"], r.get("category", ""), r.get("merchant", ""),
            r.get("note", ""), r.get("fee"), source, r.get("member") or member, LEDGER,
            r.get("kind", "expense"), r.get("account_id"), r.get("to_account_id"),
            r.get("to_member"), recurring)


def add(rows: list[dict], source: str, member: str, path: str) -> list[int]:
    with closing(connect(path)) as con:
        con.execute("BEGIN IMMEDIATE")
        ids = [con.execute(INSERT.format(""), _values(r, source, member)).lastrowid for r in rows]
        con.execute("COMMIT")
    return ids


def load_entries(path: str) -> pd.DataFrame:
    """Every shared entry that is not deleted, newest first."""
    with closing(connect(path)) as con:
        df = pd.read_sql(
            "SELECT id, spent_on, amount, category, merchant, note, fee, member, kind, "
            "account_id, to_account_id, to_member, recurring_id "
            "FROM expenses WHERE deleted_at IS NULL AND private = 0 AND ledger = ? "
            "ORDER BY spent_on DESC, id DESC", con, params=(LEDGER,))
    for column in ("account_id", "to_account_id", "recurring_id"):
        df[column] = df[column].astype("Int64")
    # pandas can turn an empty name into NaN, which counts as true and prints as "nan"
    df["to_member"] = df.to_member.astype(object).where(df.to_member.notna(), None)
    return df


def expenses_of(entries: pd.DataFrame) -> pd.DataFrame:
    """Only money that left the family. Income and transfers are not spending."""
    return entries[entries.kind == "expense"].reset_index(drop=True)


def load(path: str) -> pd.DataFrame:
    return expenses_of(load_entries(path))


def hidden_count(path: str) -> int:
    """Private or Business rows that an older version of the app saved."""
    with closing(connect(path)) as con:
        return con.execute(
            "SELECT COUNT(*) FROM expenses WHERE deleted_at IS NULL "
            "AND (private <> 0 OR ledger <> ?)", (LEDGER,)).fetchone()[0]


def update(expense_id: int, fields: dict, path: str) -> None:
    keys = [k for k in COLUMNS if k in fields]   # only known columns reach the SQL
    if keys:
        _run(path, f"UPDATE expenses SET {', '.join(k + ' = ?' for k in keys)}, updated_at = ? "
                   "WHERE id = ?", (*[fields[k] for k in keys], _now(), expense_id))


def soft_delete(expense_id: int, path: str) -> None:
    _run(path, "UPDATE expenses SET deleted_at = ? WHERE id = ?", (_now(), expense_id))


def restore(expense_id: int, path: str) -> None:
    _run(path, "UPDATE expenses SET deleted_at = NULL WHERE id = ?", (expense_id,))


# ---- days with no expense ----

def add_quiet_day(day: date, member: str, path: str) -> None:
    _run(path, "INSERT OR IGNORE INTO quiet_days VALUES (?, ?)", (day.isoformat(), member))


def quiet_days(path: str) -> set[str]:
    with closing(connect(path)) as con:
        return {r[0] for r in con.execute("SELECT day FROM quiet_days")}


# ---- goal ----

def add_goal_move(amount: float, day: date, member: str, path: str) -> None:
    _run(path, "INSERT INTO goal_moves (moved_on, amount, member) VALUES (?,?,?)",
         (day.isoformat(), amount, member))


def undo_goal_move(path: str) -> None:
    _run(path, "DELETE FROM goal_moves WHERE id = (SELECT MAX(id) FROM goal_moves)")


def goal_moves(path: str) -> list[dict]:
    with closing(connect(path)) as con:
        return [{"moved_on": d, "amount": a, "member": m} for d, a, m in con.execute(
            "SELECT moved_on, amount, member FROM goal_moves ORDER BY id DESC")]


def save_photo(data: bytes, path: str) -> None:
    _run(path, "INSERT OR REPLACE INTO photo VALUES (1, ?)", (data,))


def load_photo(path: str) -> bytes | None:
    with closing(connect(path)) as con:
        row = con.execute("SELECT data FROM photo WHERE id = 1").fetchone()
    return row[0] if row else None


# ---- reviews: the facts and the chosen step of each week ----

def save_review(week: date, facts: dict, script: str, path: str) -> None:
    _run(path, "INSERT OR REPLACE INTO reviews VALUES (?,?,?,?)",
         (week.isoformat(), json.dumps(facts), script, _now()))


def load_step(week: date, path: str) -> dict | None:
    with closing(connect(path)) as con:
        row = con.execute("SELECT facts FROM reviews WHERE week_start = ?",
                          (week.isoformat(),)).fetchone()
    return json.loads(row[0]).get("step") if row else None


# ---- nudges ----

def add_nudge(kind: str, day: date, path: str) -> int:
    return _run(path, "INSERT INTO nudges (kind, fired_on) VALUES (?,?)", (kind, day.isoformat()))


def answer_nudge(nudge_id: int, answer: str, path: str) -> None:
    _run(path, "UPDATE nudges SET answer = ? WHERE id = ?", (answer, nudge_id))


def nudged_recently(kind: str, today: date, path: str) -> bool:
    since = (today - timedelta(days=6)).isoformat()
    with closing(connect(path)) as con:
        return con.execute("SELECT 1 FROM nudges WHERE kind = ? AND fired_on >= ?",
                           (kind, since)).fetchone() is not None


# ---- accounts ----

def accounts(path: str) -> list[dict]:
    with closing(connect(path)) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute("SELECT * FROM accounts ORDER BY id")]


def save_account(account: dict, path: str) -> int:
    values = [account[k] for k in ("name", "kind", "last4", "holder", "opening")]
    if account.get("id"):
        _run(path, "UPDATE accounts SET name=?, kind=?, last4=?, holder=?, opening=? WHERE id=?",
             (*values, account["id"]))
        return account["id"]
    return _run(path, "INSERT INTO accounts (name, kind, last4, holder, opening) "
                      "VALUES (?,?,?,?,?)", values)


def delete_account(account_id: int, path: str) -> bool:
    """Refuse if an entry or a recurring entry still uses the account."""
    if any(account_id in (r["entry"].get("account_id"), r["entry"].get("to_account_id"))
           for r in recurring(path)):
        return False
    with closing(connect(path)) as con:
        return con.execute(
            "DELETE FROM accounts WHERE id = ? AND NOT EXISTS (SELECT 1 FROM expenses "
            "WHERE deleted_at IS NULL AND ? IN (account_id, to_account_id))",
            (account_id, account_id)).rowcount == 1


# ---- recurring entries ----

def recurring(path: str) -> list[dict]:
    with closing(connect(path)) as con:
        con.row_factory = sqlite3.Row
        return [{**dict(r), "entry": json.loads(r["entry"])}
                for r in con.execute("SELECT * FROM recurring ORDER BY id")]


def save_recurring(r: dict, path: str) -> None:
    values = (r["freq"], r["day"], r["start"], int(r["active"]), json.dumps(r["entry"]))
    if r.get("id"):
        _run(path, "UPDATE recurring SET freq=?, day=?, start=?, active=?, entry=? WHERE id=?",
             (*values, r["id"]))
    else:
        _run(path, "INSERT INTO recurring (freq, day, start, active, entry) VALUES (?,?,?,?,?)",
             values)


def delete_recurring(recurring_id: int, path: str) -> None:
    _run(path, "DELETE FROM recurring WHERE id = ?", (recurring_id,))


def run_recurring(today: date, path: str, look_back: int = 62) -> int:
    """Add each recurring entry that is due. Opening the book twice adds nothing new."""
    added = 0
    for r in recurring(path):
        first = date.fromisoformat(r["start"])
        if r["done_until"]:
            first = max(first, date.fromisoformat(r["done_until"]) + timedelta(days=1))
        first = max(first, today - timedelta(days=look_back))
        if not r["active"] or first > today:
            continue
        days = [first + timedelta(days=i) for i in range((today - first).days + 1)]
        with closing(connect(path)) as con:
            con.execute("BEGIN IMMEDIATE")
            for day in days:
                if r["freq"] == "daily" or day.day == r["day"]:
                    entry = {**r["entry"], "spent_on": day.isoformat()}
                    added += con.execute(INSERT.format("OR IGNORE"), _values(
                        entry, "recurring", "", r["id"])).rowcount
            con.execute("UPDATE recurring SET done_until = ? WHERE id = ?",
                        (today.isoformat(), r["id"]))
            con.execute("COMMIT")
    return added


# ---- wish list: things the family chose to sleep on ----

def add_wish(item: str, entry: dict, day: date, path: str) -> int:
    return _run(path, "INSERT INTO wishes (asked_on, item, entry) VALUES (?,?,?)",
                (day.isoformat(), item, json.dumps(entry)))


def open_wishes(path: str) -> list[dict]:
    with closing(connect(path)) as con:
        return [{"id": i, "asked_on": d, "item": t, "entry": json.loads(e)}
                for i, d, t, e in con.execute(
                    "SELECT id, asked_on, item, entry FROM wishes WHERE answer IS NULL ORDER BY id")]


def answer_wish(wish_id: int, answer: str, path: str) -> None:
    """answer: bought or dropped. This shows how often waiting helps."""
    _run(path, "UPDATE wishes SET answer = ? WHERE id = ?", (answer, wish_id))


# ---- what Sarvam cost ----

def add_usage(lines: list[dict], day: date, path: str) -> None:
    with closing(connect(path)) as con:
        con.executemany("INSERT INTO usage (day, call, ms, rupees, detail) VALUES (?,?,?,?,?)",
                        [(day.isoformat(), x["call"], x["ms"], x["rupees"], x["detail"])
                         for x in lines])


def usage(path: str, month: str) -> list[dict]:
    with closing(connect(path)) as con:
        return [{"call": c, "times": n, "rupees": r, "ms": m} for c, n, r, m in con.execute(
            "SELECT call, COUNT(*), SUM(rupees), AVG(ms) FROM usage WHERE day LIKE ? "
            "GROUP BY call ORDER BY 3 DESC", (month + "%",))]


def calls_today(call: str, day: date, path: str) -> int:
    with closing(connect(path)) as con:
        return con.execute("SELECT COUNT(*) FROM usage WHERE day = ? AND call = ?",
                           (day.isoformat(), call)).fetchone()[0]


# ---- facts: what the family told us about its home ----

def save_fact(kind: str, subject: str, value: str, day: date, path: str) -> None:
    """One value for each kind and subject. A new answer replaces the old one."""
    _run(path, "INSERT INTO facts (kind, subject, value, said_on) VALUES (?,?,?,?) "
               "ON CONFLICT (kind, subject) DO UPDATE SET value = excluded.value, "
               "said_on = excluded.said_on", (kind, subject, value, day.isoformat()))


def facts(path: str) -> list[dict]:
    with closing(connect(path)) as con:
        return [{"id": i, "kind": k, "subject": s, "value": v, "said_on": d}
                for i, k, s, v, d in con.execute(
                    "SELECT id, kind, subject, value, said_on FROM facts ORDER BY kind, subject")]


def delete_fact(fact_id: int, path: str) -> None:
    _run(path, "DELETE FROM facts WHERE id = ?", (fact_id,))


# ---- questions: one gap a day ----

def add_question(key: str, day: date, path: str) -> None:
    """asked_on is the last day that the app showed it, so an answer brings no second one."""
    _run(path, "INSERT INTO questions (key, asked_on) VALUES (?,?) ON CONFLICT (key) DO UPDATE "
               "SET asked_on = excluded.asked_on WHERE status = 'open'", (key, day.isoformat()))


def questions(path: str) -> list[dict]:
    """Newest first. status is open, answered or skipped."""
    with closing(connect(path)) as con:
        return [{"id": i, "key": k, "asked_on": d, "status": s, "answer": a}
                for i, k, d, s, a in con.execute(
                    "SELECT id, key, asked_on, status, answer FROM questions "
                    "ORDER BY asked_on DESC, id DESC")]


def close_question(key: str, status: str, answer: str, path: str) -> None:
    _run(path, "UPDATE questions SET status = ?, answer = ? WHERE key = ?", (status, answer, key))


# ---- savings: what the family owns, owes and insures ----

HOLDING = ("kind", "name", "holder", "low", "high", "monthly", "ends_on", "said_on")


def holdings(path: str) -> list[dict]:
    with closing(connect(path)) as con:
        return [dict(zip(("id", *HOLDING), r)) for r in con.execute(
            f"SELECT id, {', '.join(HOLDING)} FROM holdings ORDER BY high DESC, id")]


def save_holding(h: dict, path: str) -> None:
    values = tuple(h[k] for k in HOLDING)
    if h.get("id"):
        _run(path, f"UPDATE holdings SET {', '.join(f'{k} = ?' for k in HOLDING)} WHERE id = ?",
             (*values, h["id"]))
    else:
        _run(path, f"INSERT INTO holdings ({', '.join(HOLDING)}) "
                   f"VALUES ({', '.join('?' * len(HOLDING))})", values)


def delete_holding(holding_id: int, path: str) -> None:
    _run(path, "DELETE FROM holdings WHERE id = ?", (holding_id,))


# ---- deals: what the family decided ----

def answer_deal(deal: str, answer: str, day: date, path: str) -> None:
    """answer: taken or no."""
    _run(path, "INSERT INTO deal_answers (deal, answer, day) VALUES (?,?,?) ON CONFLICT (deal) "
               "DO UPDATE SET answer = excluded.answer, day = excluded.day",
         (deal, answer, day.isoformat()))


def forget_deal(deal: str, path: str) -> None:
    _run(path, "DELETE FROM deal_answers WHERE deal = ?", (deal,))


def deal_answers(path: str) -> dict[str, dict]:
    with closing(connect(path)) as con:
        return {d: {"answer": a, "day": day} for d, a, day in con.execute(
            "SELECT deal, answer, day FROM deal_answers")}
