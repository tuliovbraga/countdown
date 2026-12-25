"""The solver must obey the rules and agree with a slow, unpruned search."""
import random
from collections import Counter
from itertools import combinations

import pytest

from countdown.game import draw_target, draw_tiles
from countdown.solver import solve


def assert_valid_solution(tiles, solution):
    """Replay the steps and check every rule of the numbers round."""
    pool = Counter(tiles)
    for step in solution.steps:
        for operand in (step.left, step.right):
            assert pool[operand] > 0, f"{operand} is not available in {step}"
            pool[operand] -= 1
        expected = {
            "+": step.left + step.right,
            "-": step.left - step.right,
            "*": step.left * step.right,
            "/": step.left / step.right,
        }[step.op]
        assert expected == step.result, f"wrong arithmetic in {step}"
        assert step.result > 0 and step.result == int(step.result)
        pool[step.result] += 1
    assert pool[solution.value] > 0, "final value was never produced"


def all_reachable_values(tiles):
    """Slow, unpruned reference implementation used to cross-check the solver."""
    seen_states = set()
    values = set()

    def go(items):
        key = tuple(sorted(items))
        if key in seen_states:
            return
        seen_states.add(key)
        values.update(items)
        for i, j in combinations(range(len(items)), 2):
            a, b = sorted((items[i], items[j]), reverse=True)
            rest = [x for k, x in enumerate(items) if k not in (i, j)]
            results = {a + b, a * b}
            if a > b:
                results.add(a - b)
            if a % b == 0:
                results.add(a // b)
            for result in results:
                go(rest + [result])

    go(list(tiles))
    return values


def test_classic_exact_solution():
    tiles = [100, 75, 50, 25, 6, 3]
    solution = solve(tiles, 952)
    assert solution.value == 952
    assert_valid_solution(tiles, solution)


def test_single_tile_needs_no_steps():
    solution = solve([10], 999)
    assert solution.value == 10
    assert solution.steps == ()


def test_prefers_using_a_tile_directly():
    solution = solve([100, 3, 2, 1], 100)
    assert solution.value == 100
    assert solution.steps == ()


def test_prefers_the_shortest_solution():
    solution = solve([100, 3, 2, 1], 103)
    assert [str(s) for s in solution.steps] == ["100 + 3 = 103"]


def test_closest_value_when_exact_is_impossible():
    solution = solve([1, 1], 100)
    assert solution.value == 2
    assert [str(s) for s in solution.steps] == ["1 + 1 = 2"]


def test_does_not_need_every_tile():
    tiles = [8, 7, 7, 7, 7, 7]
    solution = solve(tiles, 56)
    assert solution.value == 56
    assert len(solution.steps) == 1
    assert_valid_solution(tiles, solution)


def test_empty_tiles_rejected():
    with pytest.raises(ValueError):
        solve([], 100)


def test_input_is_not_modified():
    tiles = [100, 75, 6, 3]
    solve(tiles, 500)
    assert tiles == [100, 75, 6, 3]


@pytest.mark.parametrize("seed", range(12))
def test_matches_brute_force(seed):
    rng = random.Random(seed)
    tiles = draw_tiles(rng.randint(0, 4), rng)
    target = draw_target(rng)

    solution = solve(tiles, target)

    assert_valid_solution(tiles, solution)
    best_distance = min(abs(target - v) for v in all_reachable_values(tiles))
    assert abs(target - solution.value) == best_distance