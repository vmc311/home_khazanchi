"""One SQLite file holds one family's book."""
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta

import pandas as pd

from config import LEDGER

COLUMNS = ["spent_on", "amount", "category", "merchant", "note", "fee", "member"]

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


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def connect(path: str) -> sqlite3.Connection:
    """Open the book and bring an old file up to date. Old rows are kept."""
    con = sqlite3.connect(path, timeout=10, isolation_level=None)
    if con.execute("PRAGMA user_version").fetchone()[0] < 1:
        con.execute("BEGIN IMMEDIATE")
        try:
            # check again: another visitor may have updated the file meanwhile
            if con.execute("PRAGMA user_version").fetchone()[0] < 1:
                for statement in (*BASE, *V1):
                    con.execute(statement)
                con.execute("PRAGMA user_version = 1")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            con.close()
            raise
    return con


def _run(path: str, sql: str, params=()) -> int:
    with closing(connect(path)) as con:
        return con.execute(sql, params).lastrowid


# ---- expenses ----

def add(rows: list[dict], source: str, member: str, path: str) -> list[int]:
    ids = []
    with closing(connect(path)) as con:
        con.execute("BEGIN IMMEDIATE")
        for r in rows:
            ids.append(con.execute(
                "INSERT INTO expenses (spent_on, amount, category, merchant, note, fee, "
                "source, member, ledger, private) VALUES (?,?,?,?,?,?,?,?,?,0)",
                (r["spent_on"], r["amount"], r["category"], r.get("merchant", ""),
                 r.get("note", ""), r.get("fee"), source, r.get("member") or member, LEDGER),
            ).lastrowid)
        con.execute("COMMIT")
    return ids


def load(path: str) -> pd.DataFrame:
    """Every shared home expense that is not deleted, newest first."""
    with closing(connect(path)) as con:
        return pd.read_sql(
            "SELECT id, spent_on, amount, category, merchant, note, fee, member "
            "FROM expenses WHERE deleted_at IS NULL AND private = 0 AND ledger = ? "
            "ORDER BY spent_on DESC, id DESC", con, params=(LEDGER,))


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
