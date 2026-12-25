"""The terminal game, played by a very obedient contestant."""
import random

import pytest

from countdown import cli
from countdown.game import draw_target, draw_tiles, score


def feed_input(monkeypatch, answers):
    iterator = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(iterator))


def test_read_int_retries_until_valid(monkeypatch, capsys):
    feed_input(monkeypatch, ["abc", "9", "-1", " 3 "])
    assert cli.read_int("? ", 0, 4) == 3
    out = capsys.readouterr().out
    assert out.count("Please enter a whole number.") == 1
    assert out.count("Please enter a number from 0 to 4.") == 2


def test_play_round_scores_a_valid_answer(monkeypatch, capsys):
    # Replay the same seeded draws to know which tile we may type.
    rng = random.Random(1)
    tiles = draw_tiles(2, rng)
    target = draw_target(rng)
    feed_input(monkeypatch, ["2", str(tiles[0])])

    points = cli.play_round(random.Random(1), 30, clock=iter([0.0, 5.0]).__next__)

    assert points == score(tiles[0], target)
    out = capsys.readouterr().out
    assert f"Target:  {target}" in out
    assert f"Your result: {tiles[0]}" in out
    assert "Solver's best:" in out


def test_play_round_too_slow_scores_nothing(monkeypatch, capsys):
    rng = random.Random(1)
    tiles = draw_tiles(2, rng)
    feed_input(monkeypatch, ["2", str(tiles[0])])

    points = cli.play_round(random.Random(1), 30, clock=iter([0.0, 99.0]).__next__)

    assert points == 0
    assert "Too slow" in capsys.readouterr().out


def test_play_round_reports_invalid_calculation(monkeypatch, capsys):
    feed_input(monkeypatch, ["2", "garbage"])

    points = cli.play_round(random.Random(1), 30, clock=iter([0.0, 1.0]).__next__)

    assert points == 0
    assert "Invalid:" in capsys.readouterr().out


def test_main_plays_a_round_then_quits(monkeypatch, capsys):
    feed_input(monkeypatch, ["2", "garbage", "n"])
    assert cli.main(["--seed", "1"]) == 0
    assert "Final score: 0 over 1 round(s)" in capsys.readouterr().out


def test_main_handles_end_of_input(monkeypatch, capsys):
    def raise_eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    assert cli.main([]) == 0
    assert "Final score: 0 over 0 round(s)" in capsys.readouterr().out


def test_main_rejects_non_positive_time_limit():
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--time-limit", "0"])
    assert excinfo.value.code == 2


def test_writing_time_extends_the_deadline(monkeypatch, capsys):
    feed_input(monkeypatch, ["2", "garbage"])

    cli.play_round(random.Random(1), 30, clock=iter([0.0, 40.0]).__next__)

    assert "Too slow" not in capsys.readouterr().out


def test_main_rejects_negative_writing_time():
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--writing-time", "-1"])
    assert excinfo.value.code == 2
