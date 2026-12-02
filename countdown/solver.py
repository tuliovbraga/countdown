"""Exhaustive solver for the Countdown numbers round.

Public functions:

* ``solve(tiles, target)``: the reachable value closest to the target, with the
  steps that build it.
* ``reachable_values(tiles, ops)``: every reachable value and the fewest tiles
  needed to make it (optionally with some operators banned).

The solver works over *subsets of tiles*. For every subset it records each
value that can be made using exactly those tiles, and how it was made. A subset
is solved by splitting it into two smaller subsets and combining one value from
each with + - * /.

Subsets are visited smallest first, and a value is only recorded the first time
it appears, so the solution returned uses as few tiles (and therefore as few
steps) as possible among those reaching the best value.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    """One arithmetic step, e.g. ``100 + 6 = 106``."""

    left: int
    op: str
    right: int
    result: int

    def __str__(self) -> str:
        return f"{self.left} {self.op} {self.right} = {self.result}"


@dataclass(frozen=True)
class Solution:
    """The value closest to the target and the steps that build it.

    ``steps`` is empty when the best value is simply one of the tiles.
    """

    value: int
    steps: tuple[Step, ...]


# How a value was made: (mask of left operand, left, operator, mask of right, right)
_Origin = tuple[int, int, str, int, int]
_Table = dict[int, "_Origin | None"]


def solve(tiles: Sequence[int], target: int) -> Solution:
    """Find the reachable value closest to ``target`` using any subset of ``tiles``."""
    if not tiles:
        raise ValueError("at least one tile is required")

    reachable: dict[int, _Table] = {}
    best_value = tiles[0]
    best_distance = abs(target - best_value)
    best_mask = 1

    for mask, table in _build_tables(tiles, reachable):
        for value in table:
            distance = abs(target - value)
            if distance < best_distance:  # strict: earlier = fewer tiles wins ties
                best_value, best_distance, best_mask = value, distance, mask
        if best_distance == 0:
            break

    return Solution(best_value, tuple(_steps(reachable, best_mask, best_value)))


def reachable_values(tiles: Sequence[int], ops: str = "+-*/") -> dict[int, int]:
    """Map every reachable value to the fewest tiles needed to make it.

    ``ops`` restricts the operators allowed, e.g. ``"+-*"`` to forbid division.
    A tile on its own counts as reachable using one tile.
    """
    if not tiles:
        raise ValueError("at least one tile is required")
    fewest: dict[int, int] = {}
    for mask, table in _build_tables(tiles, {}, ops):
        size = _popcount(mask)
        for value in table:
            fewest.setdefault(value, size)  # masks arrive smallest first
    return fewest


def _build_tables(
    tiles: Sequence[int], reachable: dict[int, _Table], ops: str = "+-*/"
) -> Iterator[tuple[int, _Table]]:
    """Yield ``(mask, table)`` for every non-empty subset of tiles, smallest first.

    Each table is also stored in ``reachable`` so later subsets (and the caller)
    can look up how a value was made.
    """
    for mask in sorted(range(1, 1 << len(tiles)), key=_popcount):
        table: _Table = {}
        if mask & (mask - 1) == 0:  # exactly one tile
            table[tiles[mask.bit_length() - 1]] = None
        else:
            part = (mask - 1) & mask
            while part:
                other = mask ^ part
                if part > other:  # visit each unordered split once
                    _combine(reachable[part], part, reachable[other], other, table, ops)
                part = (part - 1) & mask
        reachable[mask] = table
        yield mask, table


def _popcount(number: int) -> int:
    return bin(number).count("1")


def _combine(
    left: _Table,
    left_mask: int,
    right: _Table,
    right_mask: int,
    out: _Table,
    ops: str = "+-*/",
) -> None:
    """Add every value obtainable from one value of each table to ``out``."""
    for a in left:
        for b in right:
            if a >= b:
                hi, hi_mask, lo, lo_mask = a, left_mask, b, right_mask
            else:
                hi, hi_mask, lo, lo_mask = b, right_mask, a, left_mask

            results = []
            if "+" in ops:
                results.append((hi + lo, "+"))
            if lo != 1:  # x * 1 and x / 1 change nothing
                if "*" in ops:
                    results.append((hi * lo, "*"))
                if "/" in ops and hi % lo == 0:
                    results.append((hi // lo, "/"))
            if "-" in ops and hi != lo:  # the result of a subtraction must be positive
                results.append((hi - lo, "-"))

            for value, op in results:
                if value not in out:
                    out[value] = (hi_mask, hi, op, lo_mask, lo)


def _steps(reachable: dict[int, _Table], mask: int, value: int) -> list[Step]:
    """Rebuild the steps that produce ``value`` from the tiles in ``mask``."""
    origin = reachable[mask][value]
    if origin is None:
        return []
    left_mask, left, op, right_mask, right = origin
    return [
        *_steps(reachable, left_mask, left),
        *_steps(reachable, right_mask, right),
        Step(left, op, right, value),
    ]