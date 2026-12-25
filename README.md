# Countdown: search, structure and strategy

I built a solver for a television numbers game and found a second question hiding in it. Which answers can the arithmetic reach, and which can a search find within its budget? Then I asked the letters the same thing.

| Round | You get | Play | Read |
|---|---|---|---|
| Numbers | six tiles and a three-digit target | `python -m countdown` | [numbers case study](notebooks/countdown_case_study.ipynb) |
| Letters | nine letters from two stacks | `python -m countdown letters` | [letters case study](notebooks/countdown_letters_case_study.ipynb) |

## Numbers: one result

Across 1,896 solvable simulated rounds, a guided running-total search found an exact answer within 30 candidate operations in **4.0%** of them. The answers were all there. Finding them is another matter.

![Guided searches: the running total leads at 100 operations, full search at 300](figures/search_budget.png)

*Share of solvable simulated rounds answered exactly within the budget. Both searches head for whatever is closest to the target. At 100 operations: running total 15.5%, full search 13.0%. At 300: 19.0% and 27.6%. Source: notebook §5.3.*

## Numbers: how many large tiles?

| Large tiles | Expected score / 10 | Targets with an exact answer | Score using at most four tiles |
|---:|---:|---:|---:|
| 0 | 9.345 | 83.7% | 4.807 |
| 1 | 9.934 | 97.8% | 7.898 |
| 2 | 9.940 | 98.0% | 8.259 |
| 3 | 9.832 | 94.5% | 8.013 |
| 4 | 9.704 | 90.2% | 7.404 |

*1,000 random tile draws per choice, each checked against all 900 targets.*

- **One or two large tiles are practically level.** Two minus one is 0.006 ± 0.012 points (approximate 95% interval), and I chose that pair after seeing the table.
- **Shared factors seem to matter.** With four large tiles, swapping 25/50/75/100 for 23/47/71/97 lifts exact coverage from 89.7% to 96.3%. Suggestive, though not a clean isolation.
- **Division earns its keep with four large tiles.** Removing it costs 62.4 percentage points of exact answers, against 2.2 with two.
- **A running total goes a long way, given time.** With two large tiles it keeps 96.4% of full-search coverage for 40% of the median exhaustive effort.

**What this cannot tell you:** how fast a person thinks. Candidate operations are not seconds, the rounds are simulated and no contestants were timed.

## Letters: how many vowels?

| Vowels | Expected points | Seven letters or more | Nine-letter word |
|---:|---:|---:|---:|
| 3 | 7.21 | 71.9% | 2.7% |
| 4 | 7.38 | 72.1% | 4.1% |
| 5 | 6.79 | 59.3% | 1.3% |

*20,000 first-round selections per choice, scored for a player who always finds a longest word in my list.*

![Share of selections with a word of at least each length, by vowel count](figures/letters_vowels.png)

- **Knowing words matters.** With four vowels, everyday words alone find the longest available length in 60.2% of selections. Wider reading lifts that to 75.9%.
- **Endings are a start.** Looking only for -s, -ed, -er, -ing, -est and -ly finds it in 60.8%, even with every word known.
- **Look before the ninth letter.** Choosing its stack after seeing eight averages 7.64 points, against 7.35 for always taking a consonant.

Vocabulary levels are a stand-in for people, not a measurement of them.

## Play

Python 3.9 or later. The game and solver need nothing else. From the project root:

```bash
python -m countdown                     # 30 s to think, plus 15 s to type
python -m countdown --time-limit 45     # longer think
python -m countdown --writing-time 0    # no grace at all
python -m countdown --seed 3            # repeatable draws and targets
python -m countdown letters             # the letters round, same timing options
```

In the letters round you pick a vowel or consonant nine times, then type your word. Declare a length first if you like (`7 younger`): get it wrong and you score nothing, as on the programme. Stacks carry over between rounds and are replaced when they run low.

The timer is checked when you press Enter; it will not interrupt you. Type something like `(100+6)*3` (`×`, `÷`, `x` and `−` work too). Ctrl+C ends the session. After `pip install -e .` the `countdown` command works from anywhere.

## Solve from Python

```python
from countdown import evaluate, solve, reachable_values

tiles = [100, 75, 50, 25, 6, 3]
evaluate("((100+6)*3*75-50)/25", tiles)  # 952
solve(tiles, 952).value                  # 952
reachable_values([2, 3])                 # {2: 1, 3: 1, 5: 2, 1: 2, 6: 2} (order may vary)
```

And the round that made me rethink "solvable" (needs `pip install -e ".[notebook]"`):

```python
from countdown.research import full_search, running_total

tiles = [50, 25, 9, 8, 7, 1]
769 in full_search(tiles).values    # True:  (50-1)*(8+7)+9+25
769 in running_total(tiles).values  # False: one running total cannot get there
```

```python
from countdown.letters import check_word, solve

letters = "gyhdnoeur"
check_word("hydrogen", letters)  # 8
solve(letters)[0]                # 'greyhound', worth 18
```

## Words and rules

The list is [SCOWL](http://wordlist.aspell.net/) 2020.12.07 up to size 70: British spellings, both -ise and -ize, no capitals, apostrophes or hyphens. It stands in for the Oxford Dictionary of English and will sometimes disagree with it. It ships with its [licence](countdown/letters/data/SCOWL-LICENSE.txt), and `scripts/build_wordlist.py` rebuilds it. Tile counts follow a [commonly published distribution](https://incoherency.co.uk/countdown/pages/countdown-letter-frequencies); the programme's own changes from time to time. The game is for one player, so head-to-head scoring is not modelled.

## Reproduce it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-lock.txt                # exact versions used for the saved run (Python 3.12)
pip install --no-deps -e .
pytest                                              # includes a quick run of the notebook
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/countdown_case_study.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/countdown_letters_case_study.ipynb
```

On an older Python, use `pip install -e ".[dev]"` instead of the lock file. On one CPU core the numbers notebook takes about nine minutes and the letters notebook about one. They rewrite `figures/` and `results/`, the source of the numbers above (seed 2026). Tests check that this README still agrees with those files.

## Layout

```text
countdown/        numbers round: game, expression checker, solver, research, CLI
  letters/        letters round: game, words, solver, research, CLI, word list
notebooks/        the two case studies and their plotting style
figures/          exported by the notebooks
scripts/          rebuilds the word list
results/          headline numbers, exported by the notebooks
tests/            rules, solver, methods, CLI, notebooks and README
```

