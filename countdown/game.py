"""Tiles, targets, timing and scoring for the numbers round."""
from __future__ import annotations

import random
from collections.abc import Sequence

LARGE_TILES: tuple[int, ...] = (25, 50, 75, 100)
SMALL_TILES: tuple[int, ...] = tuple(n for n in range(1, 11) for _ in range(2))
NUM_TILES = 6
TARGET_MIN = 100
TARGET_MAX = 999
TIME_LIMIT_SECONDS = 30.0  # thinking time
WRITING_TIME_SECONDS = 15.0  # extra time to type the calculation

# (maximum distance from the target, points awarded), checked in order.
_SCORE_BANDS = ((0, 10), (5, 7), (10, 5))


def draw_tiles(
    n_large: int,
    rng: random.Random | None = None,
    large_pool: Sequence[int] = LARGE_TILES,
) -> list[int]:
    """Draw six tiles: ``n_large`` from the large pool, the rest from the small pool.

    Pass a seeded ``random.Random`` as ``rng`` for reproducible draws. ``large_pool``
    lets experiments swap in different large tiles (the real game uses 25/50/75/100).
    """
    if not 0 <= n_large <= len(large_pool):
        raise ValueError(f"n_large must be between 0 and {len(large_pool)}")
    if rng is None:
        rng = random.Random()
    tiles = rng.sample(list(large_pool), n_large) + rng.sample(
        SMALL_TILES, NUM_TILES - n_large
    )
    return sorted(tiles, reverse=True)  # large numbers first, for readability


def draw_target(rng: random.Random | None = None) -> int:
    """Draw a random three-digit target."""
    if rng is None:
        rng = random.Random()
    return rng.randint(TARGET_MIN, TARGET_MAX)


def score(result: int | None, target: int) -> int:
    """Points for a round: 10 exact, 7 within 5, 5 within 10, otherwise 0."""
    if result is None:
        return 0
    distance = abs(target - result)
    for max_distance, points in _SCORE_BANDS:
        if distance <= max_distance:
            return points
    return 0