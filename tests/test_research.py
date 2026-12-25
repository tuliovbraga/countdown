"""Restricted methods must never reach more than the full search."""
import random

import pytest

pytest.importorskip("numpy")

from countdown.game import draw_tiles
from countdown.research import (
    find_effort,
    full_search,
    ordered_running_total,
    reachable_with_rules,
    running_total,
    two_running_totals,
)
from countdown.solver import reachable_values

# 769 = (50 - 1) * (8 + 7) + 9 + 25 needs two separate sub-results,
# so no running total can reach it.
HARD_TILES = [50, 25, 9, 8, 7, 1]


def random_tiles(seed):
    rng = random.Random(seed)
    return draw_tiles(rng.randint(0, 4), rng)


@pytest.mark.parametrize("seed", range(6))
def test_rules_without_restrictions_match_the_solver(seed):
    tiles = random_tiles(seed)
    assert set(reachable_with_rules(tiles)) == set(reachable_values(tiles))
    assert reachable_with_rules(tiles) == reachable_values(tiles)


@pytest.mark.parametrize("seed", range(6))
def test_banning_all_division_matches_dropping_the_operator(seed):
    tiles = random_tiles(seed)
    banned = reachable_with_rules(tiles, allow_division=lambda *args: False)
    assert set(banned) == set(reachable_values(tiles, ops="+-*"))


def test_division_rule_sees_operand_kinds():
    # 4 can only be made as 100 / 25 (both raw large tiles) from these tiles.
    tiles = [100, 25, 3]
    assert 4 in reachable_with_rules(tiles)
    no_large_by_large = reachable_with_rules(
        tiles, allow_division=lambda hi, lo, hk, lk: not (hk == "L" and lk == "L")
    )
    assert 4 not in no_large_by_large


def test_division_rule_marks_computed_operands():
    seen = []

    def record(hi, lo, hi_kind, lo_kind):
        seen.append((hi_kind, lo_kind))
        return True

    reachable_with_rules([100, 4, 2], allow_division=record)
    assert ("L", "S") in seen  # 100 / 4
    assert ("C", "S") in seen  # (100 - 4) / 2 style: a computed dividend


@pytest.mark.parametrize("seed", range(6))
def test_methods_form_a_hierarchy(seed):
    tiles = random_tiles(seed)
    full = set(reachable_values(tiles))
    chain = running_total(tiles).values
    two = {v for v in two_running_totals(tiles).values}
    assert chain <= full
    assert ordered_running_total(tiles).values <= chain
    assert ordered_running_total(tiles, descending=False).values <= chain
    assert running_total(tiles, multiply_first=True).values <= chain
    assert running_total(tiles, ops="+-*").values <= chain
    assert {v for v in chain if v <= 999} <= two
    assert two <= {v for v in full if v <= 999}


def test_running_total_cannot_reach_a_value_needing_two_sub_results():
    assert 769 in reachable_values(HARD_TILES)
    assert 769 not in running_total(HARD_TILES).values
    assert 769 not in ordered_running_total(HARD_TILES).values


def test_multiply_first_means_no_multiplying_after_adding():
    # (2 + 3) * 4 = 20 adds before it multiplies, and it is the only way to 20 here.
    assert 20 in running_total([2, 3, 4]).values
    multiply_first = running_total([2, 3, 4], multiply_first=True).values
    assert 20 not in multiply_first
    assert 14 in multiply_first  # 4 * 3 + 2: multiply, then adjust


def test_two_tiles_have_known_values_and_effort():
    assert full_search([2, 3]).values == frozenset({2, 3, 5, 1, 6})
    assert full_search([2, 3]).candidate_steps == 3  # 3+2, 3-2, 3*2
    assert running_total([2, 3]).candidate_steps == 6  # three per starting tile
    assert ordered_running_total([3, 2]).candidate_steps == 3


def test_coverage_is_a_fraction_of_the_900_targets():
    result = full_search([100, 7])
    assert result.coverage() == pytest.approx(
        sum(100 <= v <= 999 for v in result.values) / 900
    )
    assert 0 < result.coverage() < 1


@pytest.mark.parametrize("method", ["running_total", "full"])
@pytest.mark.parametrize("guided", [False, True])
def test_find_effort_basics(method, guided):
    assert find_effort([2, 3], 6, method, guided) == 3
    assert find_effort([2, 3], 3, method, guided) == 0  # the target is a tile
    assert find_effort([2, 3], 100, method, guided) is None  # unreachable
    assert find_effort([2, 3], 6, method, guided, budget=2) is None  # out of budget


@pytest.mark.parametrize("seed", range(4))
def test_find_effort_agrees_with_reachability(seed):
    tiles = random_tiles(seed)
    chain_values = running_total(tiles).values
    full_values = set(reachable_values(tiles))
    rng = random.Random(seed)
    for _ in range(10):
        target = rng.randint(100, 999)
        found_chain = find_effort(tiles, target, "running_total", budget=10**6)
        found_full = find_effort(tiles, target, "full", budget=10**6)
        assert (found_chain is not None) == (target in chain_values)
        assert (found_full is not None) == (target in full_values)


def test_find_effort_rejects_unknown_method():
    with pytest.raises(ValueError):
        find_effort([1, 2], 3, method="magic")