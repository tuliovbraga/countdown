"""Countdown numbers round: practice game, solver and research tools.

The names exported here need only the standard library. The ``countdown.research``
module (restricted search methods and search-effort measures, used by the case-study
notebook) needs numpy and is imported separately.
"""
from .expression import InvalidCalculation, evaluate
from .game import draw_target, draw_tiles, score
from .solver import Solution, Step, reachable_values, solve

__all__ = [
    "InvalidCalculation",
    "Solution",
    "Step",
    "draw_target",
    "draw_tiles",
    "evaluate",
    "reachable_values",
    "score",
    "solve",
]