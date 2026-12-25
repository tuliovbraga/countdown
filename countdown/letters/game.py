"""Letter stacks, selection rules and scoring."""
from __future__ import annotations

import random
from collections.abc import Sequence

N_LETTERS = 9
MIN_VOWELS = 3
MIN_CONSONANTS = 4
MAX_VOWELS = N_LETTERS - MIN_CONSONANTS
MAX_CONSONANTS = N_LETTERS - MIN_VOWELS
VOWELS = "aeiou"

# A commonly published distribution: 67 vowels and 74 consonants. The programme
# changes its stacks from time to time, so treat it as an assumption.
VOWEL_COUNTS = {"a": 15, "e": 21, "i": 13, "o": 13, "u": 5}
CONSONANT_COUNTS = {
    "b": 2, "c": 3, "d": 6, "f": 2, "g": 3, "h": 2, "j": 1, "k": 1, "l": 5, "m": 4,
    "n": 8, "p": 4, "q": 1, "r": 9, "s": 9, "t": 9, "v": 1, "w": 1, "x": 1, "y": 1,
    "z": 1,
}
KINDS = ("v", "c")


def allowed_kinds(letters: Sequence[str]) -> tuple[str, ...]:
    """Which stacks may supply the next letter: "v", "c", both, or neither."""
    if len(letters) >= N_LETTERS:
        return ()
    vowels = sum(letter in VOWELS for letter in letters)
    consonants = len(letters) - vowels
    allowed = []
    if vowels < MAX_VOWELS:
        allowed.append("v")
    if consonants < MAX_CONSONANTS:
        allowed.append("c")
    return tuple(allowed)


class LetterStacks:
    """Two shuffled stacks that are not replenished between rounds."""

    def __init__(
        self,
        rng: random.Random | None = None,
        vowel_counts: dict[str, int] = VOWEL_COUNTS,
        consonant_counts: dict[str, int] = CONSONANT_COUNTS,
    ) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._counts = {"v": vowel_counts, "c": consonant_counts}
        self.reset()

    def reset(self) -> None:
        """Start again with full, freshly shuffled stacks."""
        self._stacks = {}
        for kind, counts in self._counts.items():
            tiles = [letter for letter, n in counts.items() for _ in range(n)]
            self._rng.shuffle(tiles)
            self._stacks[kind] = tiles

    def remaining(self, kind: str) -> int:
        return len(self._stacks[kind])

    def can_fill_a_round(self) -> bool:
        return self.remaining("v") >= MAX_VOWELS and self.remaining("c") >= MAX_CONSONANTS

    def draw(self, kind: str) -> str:
        """Turn over the top tile of the vowel ("v") or consonant ("c") stack."""
        if kind not in KINDS:
            raise ValueError('kind must be "v" or "c"')
        return self._stacks[kind].pop()

    def selection(self, n_vowels: int) -> list[str]:
        """Draw nine letters with a fixed number of vowels."""
        if not MIN_VOWELS <= n_vowels <= MAX_VOWELS:
            raise ValueError(f"n_vowels must be between {MIN_VOWELS} and {MAX_VOWELS}")
        return [self.draw("v") for _ in range(n_vowels)] + [
            self.draw("c") for _ in range(N_LETTERS - n_vowels)
        ]


def score(length: int) -> int:
    """One point per letter, or 18 for using all nine."""
    return 2 * N_LETTERS if length == N_LETTERS else length
