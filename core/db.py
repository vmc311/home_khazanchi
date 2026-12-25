import sqlite3
from contextlib import closing

import pandas as pd

PATH = "expenses.db"


def _connect(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE IF NOT EXISTS expenses ("
        "id INTEGER PRIMARY KEY, spent_on TEXT, amount REAL, category TEXT, "
        "merchant TEXT, note TEXT, source TEXT, "
        "member TEXT, ledger TEXT, private INTEGER)"
    )
    return con


def add(rows: list[dict], source: str, member: str, private: bool, path: str = PATH) -> None:
    with closing(_connect(path)) as con, con:
        con.executemany(
            "INSERT INTO expenses (spent_on, amount, category, merchant, note, source, member, ledger, private) "
            "VALUES (:spent_on, :amount, :category, :merchant, :note, :source, :member, :ledger, :private)",
            [{**r, "source": source, "member": member, "private": int(private)} for r in rows],
        )


def load(viewer: str, path: str = PATH) -> pd.DataFrame:
    """Shared expenses plus the viewer's own private ones."""
    with closing(_connect(path)) as con:
        return pd.read_sql(
            "SELECT * FROM expenses WHERE private = 0 OR member = ? "
            "ORDER BY spent_on DESC, id DESC",
            con, params=(viewer,),
        )
