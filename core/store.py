"""Saves the onboarding answers inside the same private database file."""
import json
import sqlite3
from contextlib import closing


def _connect(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, data TEXT)")
    return con


def save_profile(profile: dict, path: str) -> None:
    with closing(_connect(path)) as con, con:
        con.execute("INSERT OR REPLACE INTO profile VALUES (1, ?)", (json.dumps(profile),))


def load_profile(path: str) -> dict | None:
    with closing(_connect(path)) as con:
        row = con.execute("SELECT data FROM profile WHERE id = 1").fetchone()
    return json.loads(row[0]) if row else None
