"""The landing page. A new family says who they are and what they save for."""
from ui.common import Book


def needed(book: Book) -> bool:
    return False


def screen(book: Book) -> None:
    """Draws the talk. Saves the profile, then opens the Log page."""
