"""Countdown: a practice game, a solver and a small investigation.

Which answers can the arithmetic reach, and which can a search find within its
budget? The names exported here need only the standard library.
``countdown.research``, which the case-study notebook uses for the second half of
that question, needs NumPy and is imported separately.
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

__version__ = "1.3.0"