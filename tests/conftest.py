import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def book(tmp_path):
    return str(tmp_path / "book.db")


@pytest.fixture(autouse=True)
def hosted(tmp_path, monkeypatch):
    monkeypatch.setenv("BOOK_DIR", str(tmp_path / "books"))
    monkeypatch.setenv("SARVAM_API_KEY", "test")
    monkeypatch.setenv("LOCAL_MODE", "0")
