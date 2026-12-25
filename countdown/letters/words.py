"""The word list, and whether a player's word is allowed."""
from __future__ import annotations

import gzip
from collections import Counter
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

WORD_FILE = Path(__file__).with_name("data") / "words.txt.gz"
FULL_LEVEL = 70  # everything in the list: my stand-in for Dictionary Corner


class InvalidWord(ValueError):
    """Raised when a word cannot score."""


@lru_cache(maxsize=None)
def load_words() -> dict[str, int]:
    """Map each word to its SCOWL size level (lower means more common)."""
    with gzip.open(WORD_FILE, "rt", encoding="ascii") as handle:
        return {word: int(level) for word, level in map(str.split, handle)}


def can_make(word: str, letters: Sequence[str]) -> bool:
    """True if ``word`` uses no letter more often than it was drawn."""
    return not Counter(word) - Counter(letters)


def check_word(word: str, letters: Sequence[str], declared: int | None = None) -> int:
    """Return the length of a valid word, or raise ``InvalidWord`` with the reason."""
    word = word.strip().lower()
    if not word.isalpha():
        raise InvalidWord("enter one word: no spaces, hyphens or apostrophes")
    if declared is not None and declared != len(word):
        raise InvalidWord(f"you declared {declared} but wrote {len(word)} letters")
    if not can_make(word, letters):
        raise InvalidWord("that uses letters you do not have")
    if word not in load_words():
        raise InvalidWord("not in my word list")
    return len(word)
