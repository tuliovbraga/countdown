"""Draws stay inside the pools and scores follow the bands."""
import random
from collections import Counter

import pytest

from countdown.game import (
    LARGE_TILES,
    SMALL_TILES,
    TARGET_MAX,
    TARGET_MIN,
    draw_target,
    draw_tiles,
    score,
)


@pytest.mark.parametrize("n_large", range(5))
def test_draw_tiles_respects_the_pools(n_large):
    rng = random.Random(n_large)
    for _ in range(200):
        tiles = draw_tiles(n_large, rng)
        assert len(tiles) == 6
        assert tiles == sorted(tiles, reverse=True)
        counts = Counter(tiles)
        large = [t for t in tiles if t in LARGE_TILES]
        assert len(large) == n_large
        assert all(counts[t] == 1 for t in large)  # large tiles are never repeated
        assert all(counts[t] <= 2 for t in tiles if t in SMALL_TILES)


@pytest.mark.parametrize("n_large", [-1, 5, 100])
def test_draw_tiles_rejects_bad_n_large(n_large):
    with pytest.raises(ValueError):
        draw_tiles(n_large)


def test_draws_are_reproducible_with_a_seed():
    first = (draw_tiles(2, random.Random(42)), draw_target(random.Random(42)))
    second = (draw_tiles(2, random.Random(42)), draw_target(random.Random(42)))
    assert first == second


def test_target_is_always_three_digits():
    rng = random.Random(0)
    targets = {draw_target(rng) for _ in range(2000)}
    assert min(targets) >= TARGET_MIN
    assert max(targets) <= TARGET_MAX


@pytest.mark.parametrize(
    "result, expected",
    [
        (None, 0),
        (500, 10),
        (495, 7),
        (505, 7),
        (494, 5),
        (510, 5),
        (490, 5),
        (489, 0),
        (511, 0),
    ],
)
def test_score(result, expected):
    assert score(result, 500) == expected