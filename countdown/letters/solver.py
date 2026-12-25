"""Every word hiding in a selection of letters.

Words with the same letters share a key (the letters in alphabetical order).
Nine letters have at most 511 non-empty sub-selections, so looking each one up
is exhaustive and quick.
"""
from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from itertools import combinations

from .words import FULL_LEVEL, load_words


@lru_cache(maxsize=None)
def _index() -> dict[str, tuple[tuple[str, int], ...]]:
    grouped: dict[str, list[tuple[str, int]]] = {}
    for word, level in load_words().items():
        grouped.setdefault("".join(sorted(word)), []).append((word, level))
    return {key: tuple(value) for key, value in grouped.items()}


def solve(letters: Sequence[str], max_level: int = FULL_LEVEL) -> list[str]:
    """All words from ``letters``: longest first, then commonest, then A to Z.

    ``max_level`` limits the vocabulary to words listed at that SCOWL size or below.
    """
    index = _index()
    ordered = sorted(letter.lower() for letter in letters)
    keys = {
        "".join(chosen)
        for size in range(2, len(ordered) + 1)
        for chosen in combinations(ordered, size)
    }
    found = [
        (word, level)
        for key in keys
        for word, level in index.get(key, ())
        if level <= max_level
    ]
    found.sort(key=lambda item: (-len(item[0]), item[1], item[0]))
    return [word for word, _ in found]


def longest_words(letters: Sequence[str], max_level: int = FULL_LEVEL) -> list[str]:
    """Only the words of the greatest length available."""
    words = solve(letters, max_level)
    return [word for word in words if len(word) == len(words[0])]
