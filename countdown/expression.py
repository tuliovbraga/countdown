"""Check a player's calculation without trusting it.

The input is parsed into a syntax tree and walked by hand; it is never passed
to ``eval``.
"""
from __future__ import annotations

import ast
import re
from collections import Counter
from collections.abc import Iterable

MAX_LENGTH = 200

# Friendly alternatives for typing operators.
_SYMBOLS = str.maketrans(
    {"×": "*", "x": "*", "X": "*", "÷": "/", "−": "-", "–": "-"}
)

# Whitelist checked *before* parsing. This keeps Python-only syntax out
# (hex literals, 1_000, floats, names, calls, ...) so that only plain decimal
# integers, + - * / and brackets ever reach the parser.
_ALLOWED = re.compile(r"[0-9\s+\-*/()]+")


class InvalidCalculation(ValueError):
    """Raised when a calculation breaks the rules of the numbers round."""


def evaluate(expression: str, tiles: Iterable[int]) -> int:
    """Evaluate ``expression`` and return its value, enforcing countdown rules.

    * Each tile may be used at most once.
    * Only + - * / are allowed.
    * Every intermediate result must be a positive whole number
      (so no negative or zero results, and division must be exact).

    Raises ``InvalidCalculation`` with a human-readable reason otherwise.
    """
    text = expression.strip().translate(_SYMBOLS)
    if not text:
        raise InvalidCalculation("no calculation entered")
    if len(text) > MAX_LENGTH or not _ALLOWED.fullmatch(text):
        raise InvalidCalculation("use only whole numbers, + - * / and brackets")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        raise InvalidCalculation("could not parse the expression") from None

    available = Counter(tiles)
    used: Counter[int] = Counter()

    def visit(node: ast.AST) -> int:
        # `type(...) is int` rather than isinstance: bool is a subclass of int.
        if isinstance(node, ast.Constant) and type(node.value) is int:
            number = node.value
            used[number] += 1
            if used[number] > available[number]:
                raise InvalidCalculation(
                    f"{number} is not available (or used too many times)"
                )
            return number
        if isinstance(node, ast.BinOp):
            return _apply(node.op, visit(node.left), visit(node.right))
        if isinstance(node, ast.UnaryOp):
            raise InvalidCalculation("numbers cannot have a + or - sign in front")
        raise InvalidCalculation("unsupported syntax")

    return visit(tree.body)


def _apply(op: ast.operator, a: int, b: int) -> int:
    """Apply one operation; ``a`` and ``b`` are always positive integers."""
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        if a <= b:
            raise InvalidCalculation(f"{a} - {b} is not a positive number")
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    if isinstance(op, ast.Div):
        if a % b:
            raise InvalidCalculation(f"{a} / {b} is not an exact division")
        return a // b
    raise InvalidCalculation("only + - * / are allowed")