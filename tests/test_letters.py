"""The letters round: fair stacks, legal words and an honest Dictionary Corner."""
import random
from collections import Counter

import pytest

from countdown import cli
from countdown.letters import InvalidWord, LetterStacks, check_word, load_words, score, solve
from countdown.letters.cli import parse_answer, play_round
from countdown.letters.game import CONSONANT_COUNTS, VOWEL_COUNTS, VOWELS, allowed_kinds
from countdown.letters.words import can_make

EXAMPLE = list("gyhdnoeur")  # younger, hydrogen, greyhound


def test_stacks_hold_the_published_counts_and_are_not_replenished():
    stacks = LetterStacks(random.Random(0))
    assert (stacks.remaining("v"), stacks.remaining("c")) == (67, 74)
    vowels = [stacks.draw("v") for _ in range(67)]
    consonants = [stacks.draw("c") for _ in range(74)]
    assert Counter(vowels) == VOWEL_COUNTS
    assert Counter(consonants) == CONSONANT_COUNTS
    with pytest.raises(IndexError):
        stacks.draw("v")
    stacks.reset()
    assert stacks.remaining("v") == 67


@pytest.mark.parametrize("n_vowels", [3, 4, 5])
def test_selection_has_the_requested_mix(n_vowels):
    letters = LetterStacks(random.Random(1)).selection(n_vowels)
    assert len(letters) == 9
    assert sum(letter in VOWELS for letter in letters) == n_vowels


@pytest.mark.parametrize("n_vowels", [2, 6])
def test_selection_rejects_illegal_mixes(n_vowels):
    with pytest.raises(ValueError):
        LetterStacks(random.Random(1)).selection(n_vowels)


def test_the_last_tiles_are_forced_when_the_rule_requires_it():
    assert allowed_kinds([]) == ("v", "c")
    assert allowed_kinds(list("aeiou")) == ("c",)
    assert allowed_kinds(list("bcdfgh")) == ("v",)
    assert allowed_kinds(list("aeibcdfgh")) == ()


@pytest.mark.parametrize("length, points", [(0, 0), (7, 7), (8, 8), (9, 18)])
def test_score(length, points):
    assert score(length) == points


def test_the_example_round():
    assert check_word("younger", EXAMPLE, declared=7) == 7
    assert check_word("Hydrogen", EXAMPLE, declared=8) == 8
    assert solve(EXAMPLE)[0] == "greyhound"


@pytest.mark.parametrize(
    "word, declared, reason",
    [
        ("younger", 8, "declared"),
        ("greengage", None, "letters you do not have"),
        ("ghrdn", None, "not in my word list"),
        ("grey-hound", None, "no spaces"),
    ],
)
def test_words_that_cannot_score(word, declared, reason):
    with pytest.raises(InvalidWord, match=reason):
        check_word(word, EXAMPLE, declared)


def test_british_spellings_only():
    words = load_words()
    for good in ("flavour", "signalled", "realise", "realize", "realizing", "pastas"):
        assert good in words
    for bad in ("flavor", "signaled", "london", "paris"):
        assert bad not in words


@pytest.mark.parametrize("seed", range(5))
def test_solver_matches_a_scan_of_the_whole_list(seed):
    letters = LetterStacks(random.Random(seed)).selection(4)
    expected = {word for word in load_words() if can_make(word, letters)}
    found = solve(letters)
    assert len(found) == len(set(found))
    assert set(found) == expected
    assert [len(w) for w in found] == sorted(map(len, found), reverse=True)


def test_smaller_vocabulary_never_finds_more():
    assert set(solve(EXAMPLE, 35)) <= set(solve(EXAMPLE, 70))


def test_parse_answer():
    assert parse_answer("7 younger") == (7, "younger")
    assert parse_answer(" younger ") == (None, "younger")


def feed(monkeypatch, answers):
    iterator = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(iterator))


def play(monkeypatch, answer, seconds=5.0):
    stacks = LetterStacks(random.Random(3))
    word = solve(LetterStacks(random.Random(3)).selection(4))[0]
    feed(monkeypatch, ["v"] * 4 + ["c"] * 5 + [answer.format(word=word, n=len(word))])
    return word, play_round(stacks, 30, clock=iter([0.0, seconds]).__next__)


def test_a_round_scores_a_good_word(monkeypatch, capsys):
    word, points = play(monkeypatch, "{n} {word}")
    assert points == score(len(word))
    assert "Dictionary Corner" in capsys.readouterr().out


def test_a_late_word_scores_nothing(monkeypatch, capsys):
    assert play(monkeypatch, "{word}", seconds=46.0)[1] == 0
    assert "Too slow" in capsys.readouterr().out


def test_command_line_reaches_the_letters_round(monkeypatch, capsys):
    feed(monkeypatch, ["v", "c", "v", "c", "v", "c", "c", "v", "c", "", "n"])
    assert cli.main(["letters", "--seed", "1"]) == 0
    assert "Final score: 0 over 1 round(s)" in capsys.readouterr().out
