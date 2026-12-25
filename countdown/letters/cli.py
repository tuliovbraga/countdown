"""Play letters rounds in the terminal."""
from __future__ import annotations

import argparse
import random
import time
from collections.abc import Callable, Sequence

from ..game import TIME_LIMIT_SECONDS, WRITING_TIME_SECONDS
from .game import N_LETTERS, LetterStacks, allowed_kinds, score
from .solver import solve
from .words import InvalidWord, check_word

NAMES = {"v": "vowel", "c": "consonant"}


def choose_letters(stacks: LetterStacks) -> list[str]:
    """Build the selection one tile at a time, keeping to the 3 vowel / 4 consonant rule."""
    letters: list[str] = []
    while len(letters) < N_LETTERS:
        allowed = allowed_kinds(letters)
        if len(allowed) == 1:
            kind = allowed[0]
            print(f"  (it has to be a {NAMES[kind]})")
        else:
            kind = input("Vowel or consonant? (v/c) ").strip().lower()[:1]
            if kind not in allowed:
                print("Please type v or c.")
                continue
        letters.append(stacks.draw(kind))
        print("  " + " ".join(letters).upper())
    return letters


def parse_answer(raw: str) -> tuple[int | None, str]:
    """Split "7 younger" into (7, "younger"); the declared length is optional."""
    parts = raw.split()
    if len(parts) == 2 and parts[0].isdecimal():
        return int(parts[0]), parts[1]
    return None, raw.strip()


def play_round(
    stacks: LetterStacks,
    time_limit: float = TIME_LIMIT_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    writing_time: float = WRITING_TIME_SECONDS,
) -> int:
    """Play one round and return the points scored."""
    letters = choose_letters(stacks)
    print(f"\n{time_limit:.0f}s to think, plus {writing_time:.0f}s to type.")
    print("Write your word, or declare a length first: 7 younger")

    start = clock()
    raw = input("Your word: ")
    elapsed = clock() - start

    points = 0
    declared, word = parse_answer(raw)
    if elapsed > time_limit + writing_time:
        print(f"Too slow ({elapsed:.1f}s), no points.")
    elif not word:
        print("No word this time.")
    else:
        try:
            points = score(check_word(word, letters, declared))
            print(f"{word.upper()} is good ({elapsed:.1f}s)")
        except InvalidWord as err:
            print(f"No score: {err}.")
    print(f"Score this round: {points}")

    found = solve(letters)
    print("\nDictionary Corner:")
    if not found:
        print("  Nothing at all. Even the lexicographers shrugged.")
    for candidate in found[:5]:
        print(f"  {len(candidate)}  {candidate}")
    return points


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="countdown letters", description="Practise the Countdown letters round."
    )
    parser.add_argument("--time-limit", type=float, default=TIME_LIMIT_SECONDS,
                        help="thinking time in seconds (default: 30)")
    parser.add_argument("--writing-time", type=float, default=WRITING_TIME_SECONDS,
                        help="extra seconds to type the answer (default: 15)")
    parser.add_argument("--seed", type=int, help="seed for reproducible stacks")
    args = parser.parse_args(argv)
    if args.time_limit <= 0:
        parser.error("--time-limit must be positive")
    if args.writing_time < 0:
        parser.error("--writing-time cannot be negative")

    stacks = LetterStacks(random.Random(args.seed))
    total = rounds = 0
    try:
        while True:
            if not stacks.can_fill_a_round():
                stacks.reset()
                print("The stacks were running low, so here are fresh ones.")
            total += play_round(stacks, args.time_limit, writing_time=args.writing_time)
            rounds += 1
            print(f"\nTotal after {rounds} round(s): {total}")
            if input("Play another round? (y/n) ").strip().lower() != "y":
                break
            print()
    except (EOFError, KeyboardInterrupt):
        print()
    print(f"Final score: {total} over {rounds} round(s). The stacks bear no grudge.")
    return 0
