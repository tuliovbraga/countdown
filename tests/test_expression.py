"""What counts as a legal calculation, and what gets politely refused."""
import pytest

from countdown.expression import InvalidCalculation, evaluate

TILES = [100, 75, 6, 3, 2, 1]


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("100", 100),  # a single tile is a legal answer
        ("100 + 75", 175),
        ("(100+6)*3", 318),
        ("75/3", 25),
        ("(100−75)×6", 150),  # typographic minus and multiplication sign
        ("(100 ÷ 2) x 3 ", 150),  # division sign, letter x, stray spaces
        ("((100))", 100),
    ],
)
def test_valid_expressions(expression, expected):
    assert evaluate(expression, TILES) == expected


@pytest.mark.parametrize(
    "expression, reason",
    [
        ("", "no calculation"),
        ("   ", "no calculation"),
        ("7", "not available"),  # not a tile
        ("6+6", "not available"),  # tile used twice
        ("100+100", "not available"),
        ("3-6", "not a positive"),  # negative intermediate
        ("(3-6)+100", "not a positive"),  # negative even though the total is fine
        ("100/3", "not an exact"),
        ("2**3", "only"),
        ("100//2", "only"),
        ("-5+100", "sign"),
        ("6.0+3", "whole numbers"),
        ("1_0+3", "whole numbers"),
        ("0x19", "not available"),  # 'x' is read as multiplication: 0*19
        ("True+1", "whole numbers"),
        ("__import__('os')", "whole numbers"),
        ("6+", "parse"),
        ("(6+3", "parse"),
        ("6 3", "parse"),
        ("()", "unsupported"),  # valid Python (an empty tuple), but not a calculation
        ("1+" * 150 + "1", "whole numbers"),  # too long
    ],
)
def test_invalid_expressions(expression, reason):
    with pytest.raises(InvalidCalculation, match=reason):
        evaluate(expression, TILES)


def test_duplicate_tiles_can_both_be_used():
    assert evaluate("5*5", [5, 5, 1]) == 25


def test_zero_intermediate_result_is_rejected():
    with pytest.raises(InvalidCalculation, match="not a positive"):
        evaluate("(3-3)+100", [3, 3, 100])


def test_tiles_are_not_modified():
    tiles = [100, 6, 3]
    evaluate("(100+6)*3", tiles)
    assert tiles == [100, 6, 3]
