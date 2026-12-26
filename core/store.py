"""Saves the family's setup answers inside the same book file."""
import json
from contextlib import closing

from core.db import connect


def save_profile(profile: dict, path: str) -> None:
    with closing(connect(path)) as con:
        con.execute("INSERT OR REPLACE INTO profile VALUES (1, ?)", (json.dumps(profile),))


def load_profile(path: str) -> dict | None:
    with closing(connect(path)) as con:
        row = con.execute("SELECT data FROM profile WHERE id = 1").fetchone()
    return json.loads(row[0]) if row else None
