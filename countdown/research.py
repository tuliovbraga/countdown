"""Research tools: restricted solving methods and search-effort measures.

The solver asks what the arithmetic can reach. These functions ask my second
question: what can one particular method reach, and how much searching does it
take? Candidate steps count operations tried. They say nothing about seconds, or
about how a contestant thinks.
They power the case-study notebook (``notebooks/countdown_case_study.ipynb``) and
need numpy (``pip install -e ".[notebook]"``).

A *candidate step* is one legal, non-trivial operation a person could try: the
result is a positive whole number, and multiplying or dividing by 1 is not
counted. Searches skip positions they have already seen, which is a generous
model of a tidy person with scratch paper.

Methods
-------
* **full search**: any expression tree (what the solver does).
* **running total**: start with one tile and fold in one unused tile at a time.
* **ordered running total**: the same, but tiles must be folded in a fixed
  (e.g. largest-first) order, skipping tiles as you like.
* **multiply first**: a running total in which every x or / step comes before
  every + or - step ("build a big number, then adjust it").
* **two running totals**: two independent running totals combined by one final
  operation.
"""
from __future__ import annotations

import heapq
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from .game import TARGET_MAX, TARGET_MIN

ALL_OPS = "+-*/"
LARGE_THRESHOLD = 10  # raw tiles above this value count as "large" (L), else "S"

# (dividend, divisor, dividend kind, divisor kind) -> may this division be used?
# Kinds: "L" large tile, "S" small tile, "C" a computed (intermediate) value.
DivisionRule = Callable[[int, int, str, str], bool]


@dataclass(frozen=True)
class MethodResult:
    """Values a method can reach, and how much searching that took."""

    values: frozenset[int]
    candidate_steps: int

    def coverage(self) -> float:
        """Fraction of the targets 100 to 999 that the method can hit exactly."""
        hits = sum(TARGET_MIN <= v <= TARGET_MAX for v in self.values)
        return hits / (TARGET_MAX - TARGET_MIN + 1)


def _popcount(number: int) -> int:
    return bin(number).count("1")


def operand_kind(mask: int, value: int) -> str:
    """Classify an operand: raw large tile "L", raw small tile "S", or computed "C"."""
    if mask & (mask - 1):
        return "C"
    return "L" if value > LARGE_THRESHOLD else "S"


# --------------------------------------------------------------------------
# Full search with rules (used to ban specific kinds of division)
# --------------------------------------------------------------------------
def reachable_with_rules(
    tiles: Sequence[int],
    ops: str = ALL_OPS,
    allow_division: DivisionRule | None = None,
) -> dict[int, int]:
    """Like ``solver.reachable_values`` but a rule can veto individual divisions.

    Returns a map from each reachable value to the fewest tiles needed.
    """
    count = len(tiles)
    tables: dict[int, set[int]] = {}
    fewest: dict[int, int] = {}
    for mask in sorted(range(1, 1 << count), key=_popcount):
        values: set[int] = set()
        if mask & (mask - 1) == 0:
            values.add(tiles[mask.bit_length() - 1])
        else:
            part = (mask - 1) & mask
            while part:
                other = mask ^ part
                if part > other:
                    _combine(tables[part], part, tables[other], other, values, ops, allow_division)
                part = (part - 1) & mask
        tables[mask] = values
        size = _popcount(mask)
        for value in values:
            fewest.setdefault(value, size)
    return fewest


def _combine(
    left: set[int],
    left_mask: int,
    right: set[int],
    right_mask: int,
    out: set[int],
    ops: str,
    allow_division: DivisionRule | None,
) -> None:
    for a in left:
        for b in right:
            if a >= b:
                hi, hi_mask, lo, lo_mask = a, left_mask, b, right_mask
            else:
                hi, hi_mask, lo, lo_mask = b, right_mask, a, left_mask
            if "+" in ops:
                out.add(hi + lo)
            if "-" in ops and hi != lo:
                out.add(hi - lo)
            if lo != 1:
                if "*" in ops:
                    out.add(hi * lo)
                if "/" in ops and hi % lo == 0:
                    if allow_division is None or allow_division(
                        hi, lo, operand_kind(hi_mask, hi), operand_kind(lo_mask, lo)
                    ):
                        out.add(hi // lo)


# --------------------------------------------------------------------------
# Running-total family
# --------------------------------------------------------------------------
def _fold(value: int, tile: int, ops: str) -> list[tuple[int, str]]:
    """Every legal, non-trivial result of folding ``tile`` into running total ``value``."""
    out: list[tuple[int, str]] = []
    if "+" in ops:
        out.append((value + tile, "+"))
    if "-" in ops and value != tile:
        out.append((abs(value - tile), "-"))
    if value != 1 and tile != 1:
        if "*" in ops:
            out.append((value * tile, "*"))
        if "/" in ops:
            hi, lo = (value, tile) if value >= tile else (tile, value)
            if hi % lo == 0:
                out.append((hi // lo, "/"))
    return out


def _running_total_tables(
    tiles: Sequence[int], ops: str = ALL_OPS, multiply_first: bool = False
) -> tuple[dict[int, set[int]], dict[int, set[int]], int]:
    """Per-subset running-total values (phase 0, phase 1) and the candidate steps tried.

    Phase 0 holds totals built so far; with ``multiply_first`` it holds only totals
    reached through x and / steps, and phase 1 holds totals that have started adding
    or subtracting (after which x and / are no longer allowed).
    """
    count = len(tiles)
    additive = "".join(c for c in ops if c in "+-")
    phase0: dict[int, set[int]] = {}
    phase1: dict[int, set[int]] = {}
    steps = 0
    for mask in sorted(range(1, 1 << count), key=_popcount):
        if mask & (mask - 1) == 0:
            phase0[mask] = {tiles[mask.bit_length() - 1]}
            phase1[mask] = set()
            continue
        first: set[int] = set()
        second: set[int] = set()
        for i in range(count):
            if not mask >> i & 1:
                continue
            tile = tiles[i]
            previous = mask ^ (1 << i)
            for value in phase0[previous]:
                for result, op in _fold(value, tile, ops):
                    steps += 1
                    (second if multiply_first and op in "+-" else first).add(result)
            if multiply_first:
                for value in phase1[previous]:
                    for result, _ in _fold(value, tile, additive):
                        steps += 1
                        second.add(result)
        phase0[mask] = first
        phase1[mask] = second
    return phase0, phase1, steps


def running_total(
    tiles: Sequence[int], ops: str = ALL_OPS, multiply_first: bool = False
) -> MethodResult:
    """Values reachable by folding in one tile at a time, in any order."""
    phase0, phase1, steps = _running_total_tables(tiles, ops, multiply_first)
    values: set[int] = set()
    for table in (*phase0.values(), *phase1.values()):
        values |= table
    return MethodResult(frozenset(values), steps)


def ordered_running_total(
    tiles: Sequence[int], ops: str = ALL_OPS, descending: bool = True
) -> MethodResult:
    """A running total that folds tiles in a fixed order (you may skip tiles)."""
    totals: set[int] = set()
    steps = 0
    for tile in sorted(tiles, reverse=descending):
        new = {tile}
        for value in totals:
            for result, _ in _fold(value, tile, ops):
                steps += 1
                new.add(result)
        totals |= new
    return MethodResult(frozenset(totals), steps)


def two_running_totals(
    tiles: Sequence[int], ops: str = ALL_OPS, limit: int = TARGET_MAX
) -> MethodResult:
    """Two running totals on disjoint tiles, combined by one final operation.

    Includes plain running totals (one of the two totals can be a single tile).
    Only values up to ``limit`` are kept, because only final targets matter.
    """
    phase0, _, steps = _running_total_tables(tiles, ops)
    tables = {m: np.fromiter(v, dtype=np.int64, count=len(v)) for m, v in phase0.items()}
    found = np.zeros(limit + 1, dtype=bool)

    def mark(results: np.ndarray) -> None:
        results = results[(results >= 1) & (results <= limit)]
        found[results] = True

    for table in tables.values():
        mark(table)

    masks = list(tables)
    for index, first in enumerate(masks):
        for second in masks[index + 1:]:
            if first & second:
                continue
            x = tables[first][:, None]
            y = tables[second][None, :]
            hi, lo = np.maximum(x, y), np.minimum(x, y)
            if "+" in ops:
                steps += hi.size
                mark(hi + lo)
            if "-" in ops:
                keep = hi != lo
                steps += int(keep.sum())
                mark((hi - lo)[keep])
            nonunit = lo != 1
            if "*" in ops:
                steps += int(nonunit.sum())
                mark((hi * lo)[nonunit])
            if "/" in ops:
                exact = nonunit & (hi % lo == 0)
                steps += int(exact.sum())
                mark((hi // lo)[exact])
    return MethodResult(frozenset(np.flatnonzero(found).tolist()), steps)


# --------------------------------------------------------------------------
# Full search: exhaustive effort, and effort to find a particular target
# --------------------------------------------------------------------------
def _pair_results(hi: int, lo: int) -> list[int]:
    """Legal, non-trivial results of combining two items (``hi >= lo``)."""
    out = [hi + lo]
    if hi != lo:
        out.append(hi - lo)
    if lo != 1:
        out.append(hi * lo)
        if hi % lo == 0:
            out.append(hi // lo)
    return out


def full_search(tiles: Sequence[int]) -> MethodResult:
    """Exhaustive search over any expression tree, skipping repeated positions."""
    start = tuple(sorted(tiles))
    seen = {start}
    stack = [start]
    values = set(start)
    steps = 0
    while stack:
        state = stack.pop()
        tried: set[tuple[int, int]] = set()
        for j in range(1, len(state)):
            for i in range(j):
                lo, hi = state[i], state[j]
                if (lo, hi) in tried:
                    continue
                tried.add((lo, hi))
                rest = state[:i] + state[i + 1 : j] + state[j + 1 :]
                for result in _pair_results(hi, lo):
                    steps += 1
                    values.add(result)
                    following = tuple(sorted(rest + (result,)))
                    if following not in seen:
                        seen.add(following)
                        stack.append(following)
    return MethodResult(frozenset(values), steps)


class _Done(Exception):
    """Internal signal: the search finished (``steps`` is None if over budget)."""

    def __init__(self, steps: int | None) -> None:
        self.steps = steps


def find_effort(
    tiles: Sequence[int],
    target: int,
    method: str = "running_total",
    guided: bool = False,
    budget: int = 2000,
) -> int | None:
    """Candidate steps tried before first reaching ``target``; None if not found.

    ``method`` is "running_total" or "full". An unguided search tries tiles
    largest-first and operations in the order + - x /, going deep first. A guided
    search always continues from the position closest to the target.
    Returns None if the target is not found within ``budget`` candidate steps.
    """
    if method not in ("running_total", "full"):
        raise ValueError("method must be 'running_total' or 'full'")
    if target in tiles:
        return 0
    search = _search_running_total if method == "running_total" else _search_full
    try:
        search(tuple(tiles), target, guided, budget)
    except _Done as done:
        return done.steps
    return None


def _search_running_total(tiles: tuple[int, ...], target: int, guided: bool, budget: int) -> None:
    order = sorted(range(len(tiles)), key=lambda i: -tiles[i])
    visited = {(tiles[i], 1 << i) for i in order}
    steps = 0

    def expand(value: int, mask: int) -> Iterator[tuple[int, int]]:
        nonlocal steps
        for i in order:
            if mask >> i & 1:
                continue
            for result, _ in _fold(value, tiles[i], ALL_OPS):
                steps += 1
                if steps > budget:
                    raise _Done(None)
                if result == target:
                    raise _Done(steps)
                state = (result, mask | 1 << i)
                if state not in visited:
                    visited.add(state)
                    yield state

    if not guided:

        def dfs(value: int, mask: int) -> None:
            for state in expand(value, mask):
                dfs(*state)

        for i in order:
            dfs(tiles[i], 1 << i)
        return

    heap = [(abs(tiles[i] - target), n, tiles[i], 1 << i) for n, i in enumerate(order)]
    heapq.heapify(heap)
    tie = len(heap)
    while heap:
        _, _, value, mask = heapq.heappop(heap)
        for new_value, new_mask in expand(value, mask):
            tie += 1
            heapq.heappush(heap, (abs(new_value - target), tie, new_value, new_mask))


def _search_full(tiles: tuple[int, ...], target: int, guided: bool, budget: int) -> None:
    start = tuple(sorted(tiles))
    seen = {start}
    steps = 0

    def expand(state: tuple[int, ...]) -> Iterator[tuple[int, ...]]:
        nonlocal steps
        tried: set[tuple[int, int]] = set()
        for j in range(len(state) - 1, 0, -1):  # larger operand first
            for i in range(j - 1, -1, -1):
                lo, hi = state[i], state[j]
                if (lo, hi) in tried:
                    continue
                tried.add((lo, hi))
                rest = state[:i] + state[i + 1 : j] + state[j + 1 :]
                for result in _pair_results(hi, lo):
                    steps += 1
                    if steps > budget:
                        raise _Done(None)
                    if result == target:
                        raise _Done(steps)
                    following = tuple(sorted(rest + (result,)))
                    if following not in seen:
                        seen.add(following)
                        yield following

    if not guided:

        def dfs(state: tuple[int, ...]) -> None:
            for following in expand(state):
                dfs(following)

        dfs(start)
        return

    def closeness(state: tuple[int, ...]) -> int:
        return min(abs(v - target) for v in state)

    heap = [(closeness(start), 0, start)]
    tie = 0
    while heap:
        _, _, state = heapq.heappop(heap)
        for following in expand(state):
            tie += 1
            heapq.heappush(heap, (closeness(following), tie, following))