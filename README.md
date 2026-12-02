# Countdown Practice

A practice game, an exhaustive solver, and a data-driven case study for the numbers round of the British TV show
*Countdown*.

- **Play** timed rounds in the terminal and see the solver's best answer afterwards.
- **Solve** any round from Python: the closest reachable value, with the steps that build it.
- **Read the case study** (`countdown/notebooks/countdown_case_study.ipynb`): how many large numbers to take, why, and how to
  search by hand, with the evidence.

The game and solver need only Python 3.9 or newer and nothing else. The research tools and the notebook need numpy
(plus pandas, matplotlib and Jupyter for the notebook).

## The game in one minute

You get six number tiles (some *large*: 25, 50, 75, 100; the rest *small*: 1 to 10) and a random target from 100 to 999.
Combine tiles with `+ - × ÷` to reach the target, or get as close as you can. Each tile is used at most once, and **every
intermediate result must be a positive whole number** (no negatives, no zero, no fractions, so a division must be exact).
Scoring: 10 points for an exact answer, 7 within 5, 5 within 10, otherwise 0.

The full rules, with worked examples, are in Part 1 of the notebook.

## Play it

From the project folder:

```
python -m countdown
```

Type your calculation as, for example, `(100+6)*3`. The symbols `×`, `÷`, `x` and `−` are accepted too. Options:

```
python -m countdown --time-limit 45    # seconds allowed per round (default 30)
python -m countdown --seed 3           # same tiles and targets every time
```

Press Ctrl+C at any time to stop and see your final score. To get a plain `countdown` command, install the package once
with `pip install -e .`.

## Use the solver from Python

```python
from countdown import evaluate, solve, reachable_values

tiles = [100, 75, 50, 25, 6, 3]

evaluate("((100+6)*3*75-50)/25", tiles)   # 952; raises InvalidCalculation if a rule is broken
solution = solve(tiles, 952)              # the closest reachable value to the target
solution.value                            # 952
[str(step) for step in solution.steps]    # the fewest-step sequence of operations found

reachable_values([2, 3])                  # {1: 2, 2: 1, 3: 1, 5: 2, 6: 2}: value -> fewest tiles needed
```

`solve` returns a shortest solution (fewest tiles, hence fewest steps) among those that reach the best value.
`reachable_values(tiles, ops="+-*")` lets you ban operators.

## Research tools and the case study

`countdown.research` (needs numpy) answers "what if a person only used method X, and how much work would that take?":

```python
from countdown.research import full_search, running_total

hard = [50, 25, 9, 8, 7, 1]
769 in full_search(hard).values      # True: any expression tree can reach it
769 in running_total(hard).values    # False: folding in one tile at a time cannot
```

It provides restricted search methods (running totals in several flavours, two running totals combined), rule-based bans on
particular kinds of division, and measures of search effort (`candidate_steps`, `find_effort`). The module docstring defines
every term.

The notebook uses all of this. It already contains its results and charts, so you can read it without running anything. To
rerun it (about 10 minutes):

```
pip install -e ".[notebook]"
jupyter notebook notebooks/countdown_case_study.ipynb
```

Everything in it is seeded, so a rerun reproduces the same numbers.

## Tests

```
pip install -e ".[dev]"
pytest
```

The `dev` extra includes numpy so that the research and notebook tests run instead of being skipped.


## Project layout

```
countdown/
    game.py         tiles, targets and scoring (draw_tiles accepts a custom large-tile pool for experiments)
    expression.py   safe evaluation of a player's calculation against the rules
    solver.py       exhaustive solver and reachable_values
    research.py     restricted methods and search-effort measures (needs numpy)
    cli.py          the interactive game
    __main__.py     enables `python -m countdown`
notebooks/
    countdown_case_study.ipynb   the case study, results included
tests/                           unit tests
pyproject.toml                   packaging and optional dependencies
```