"""Decides which file a visitor opens, so visitors never share a book by accident."""
import os
import re
import secrets
import tempfile

LOCAL_PATH = "expenses.db"
TOKEN = re.compile(r"[A-Za-z0-9_-]{22}")


def is_local() -> bool:
    """LOCAL_MODE=1 in .env means: one family, on their own computer."""
    return os.environ.get("LOCAL_MODE", "").strip() == "1"


def new_token() -> str:
    return secrets.token_urlsafe(16)


def valid_token(value) -> bool:
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def folder() -> str:
    path = os.environ.get("BOOK_DIR") or os.path.join(tempfile.gettempdir(), "khazanchi_books")
    os.makedirs(path, mode=0o700, exist_ok=True)
    return path


def path_for(token: str, demo: bool) -> str:
    if not valid_token(token):
        raise ValueError("bad book link")
    if is_local() and not demo:
        return LOCAL_PATH
    return os.path.join(folder(), f"{token}-{'demo' if demo else 'own'}.db")
