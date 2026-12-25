"""Play timed practice rounds in the terminal."""
from __future__ import annotations

import argparse
import random
import sys
import time
from collections.abc import Callable, Sequence

from .expression import InvalidCalculation, evaluate
from .game import (
    LARGE_TILES,
    TIME_LIMIT_SECONDS,
    WRITING_TIME_SECONDS,
    draw_target, draw_tiles,
    score,
)
from .solver import Solution, solve


def read_int(prompt: str, low: int, high: int) -> int:
    """Prompt until the user enters a whole number between ``low`` and ``high``."""
    while True:
        raw = input(prompt).strip()
        try:
            number = int(raw)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if low <= number <= high:
            return number
        print(f"Please enter a number from {low} to {high}.")


def describe_solution(solution: Solution, target: int) -> list[str]:
    """Format the solver's answer as lines of text."""
    distance = abs(target - solution.value)
    closeness = "exact" if distance == 0 else f"{distance} away"
    lines = [f"Solver's best: {solution.value} ({closeness})"]
    if solution.steps:
        lines.extend(f"  {step}" for step in solution.steps)
    else:
        lines.append(f"  Just use the tile {solution.value} directly.")
    return lines


def play_round(
    rng: random.Random,
    time_limit: float = TIME_LIMIT_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    writing_time: float = WRITING_TIME_SECONDS,
) -> int:
    """Play one round and return the points scored."""
    n_large = read_int(
        f"How many large numbers (0-{len(LARGE_TILES)})? ", 0, len(LARGE_TILES)
    )
    tiles = draw_tiles(n_large, rng)
    target = draw_target(rng)
    print(f"\nNumbers: {'  '.join(map(str, tiles))}")
    print(f"Target:  {target}")
    print(
        f"{time_limit:.0f}s to think, plus {writing_time:.0f}s to type. "
        "Example format: (100+6)*3"
    )

    start = clock()
    answer = input("Your calculation: ")
    elapsed = clock() - start

    result: int | None = None
    if elapsed > time_limit + writing_time:
        print(f"Too slow ({elapsed:.1f}s), no points. The clock was unmoved.")
    else:
        try:
            result = evaluate(answer, tiles)
            print(f"Your result: {result} ({elapsed:.1f}s)")
        except InvalidCalculation as err:
            print(f"Invalid: {err}")

    points = score(result, target)
    print(f"Score this round: {points}")

    print()
    for line in describe_solution(solve(tiles, target), target):
        print(line)
    return points


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="countdown",
        description="Practise the Countdown numbers round. Scratch paper encouraged.",
        epilog="For the letters round: countdown letters --help",
    )
    parser.add_argument(
        "--time-limit",
        type=float,
        default=TIME_LIMIT_SECONDS,
        help=f"thinking time in seconds (default: {TIME_LIMIT_SECONDS:.0f})",
    )
    parser.add_argument(
        "--writing-time",
        type=float,
        default=WRITING_TIME_SECONDS,
        help=f"extra seconds to type the answer (default: {WRITING_TIME_SECONDS:.0f})",
    )
    parser.add_argument(
        "--seed", type=int, default=None, help="seed for reproducible rounds"
    )
    args = parser.parse_args(argv)
    if args.time_limit <= 0:
        parser.error("--time-limit must be positive")
    if args.writing_time < 0:
        parser.error("--writing-time cannot be negative")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    """Run the interactive game. Returns a process exit code.

    ``countdown letters`` plays the letters round; ``countdown`` (or
    ``countdown numbers``) plays the numbers round.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["letters"]:
        from .letters.cli import main as letters_main

        return letters_main(argv[1:])
    if argv[:1] == ["numbers"]:
        argv = argv[1:]
    args = _parse_args(argv)
    rng = random.Random(args.seed)
    total = 0
    rounds = 0
    try:
        while True:
            total += play_round(rng, args.time_limit, writing_time=args.writing_time)
            rounds += 1
            print(f"\nTotal after {rounds} round(s): {total}")
            if input("Play another round? (y/n) ").strip().lower() != "y":
                break
            print()
    except (EOFError, KeyboardInterrupt):
        print()
    print(f"Final score: {total} over {rounds} round(s). Thanks for playing; the tiles will wait.")
    return 0