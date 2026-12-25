"""Experiments behind the letters-round case study (standard library only)."""
from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence

from .game import CONSONANT_COUNTS, VOWEL_COUNTS, VOWELS, LetterStacks, score
from .solver import solve
from .words import FULL_LEVEL, load_words

# Endings a player might try first.
ENDINGS = ("s", "ed", "er", "ing", "est", "ly")


def draws(
    n_vowels: int,
    n: int,
    seed: int,
    vowel_counts: dict[str, int] = VOWEL_COUNTS,
    consonant_counts: dict[str, int] = CONSONANT_COUNTS,
) -> list[list[str]]:
    """``n`` independent first-round selections, each from full stacks."""
    stacks = LetterStacks(random.Random(seed), vowel_counts, consonant_counts)
    selections = []
    for _ in range(n):
        stacks.reset()
        selections.append(stacks.selection(n_vowels))
    return selections


def best_length(letters: Sequence[str], max_level: int = FULL_LEVEL) -> int:
    """Length of the longest word available (0 if there is none)."""
    words = solve(letters, max_level)
    return len(words[0]) if words else 0


def best_length_with_endings(letters: Sequence[str]) -> int:
    """Longest word for a player who only looks for words with a familiar ending."""
    return next((len(w) for w in solve(letters) if w.endswith(ENDINGS)), 0)


def last_letter_values(first_eight: Sequence[str]) -> dict[str, float]:
    """Exact expected points for taking the ninth letter from each legal stack.

    The expectation runs over every tile still in the stack, given the eight
    already on the board (first round, full stacks to begin with).
    """
    board = Counter(first_eight)
    n_vowels = sum(board[v] for v in VOWELS)
    values = {}
    for kind, counts, held in (
        ("v", VOWEL_COUNTS, n_vowels),
        ("c", CONSONANT_COUNTS, len(first_eight) - n_vowels),
    ):
        if held >= (5 if kind == "v" else 6):
            continue  # taking this stack would break the 3 vowel / 4 consonant rule
        left = {letter: n - board[letter] for letter, n in counts.items() if n > board[letter]}
        total = sum(
            n * score(best_length([*first_eight, letter])) for letter, n in left.items()
        )
        values[kind] = total / sum(left.values())
    return values


def word_level(word: str) -> int:
    return load_words()[word]
