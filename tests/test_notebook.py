"""The notebook still runs, and the README still agrees with its saved results."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "name, outputs",
    [
        ("countdown_case_study", ("results/headline.json", "figures/search_budget.png")),
        ("countdown_letters_case_study",
         ("results/letters_headline.json", "figures/letters_vowels.png")),
    ],
)
def test_notebook_runs_in_quick_mode(name, outputs, tmp_path, monkeypatch):
    nbformat = pytest.importorskip("nbformat")
    nbclient = pytest.importorskip("nbclient")
    for module in ("ipykernel", "matplotlib", "pandas", "numpy"):
        pytest.importorskip(module)
    monkeypatch.setenv("COUNTDOWN_QUICK", "1")
    monkeypatch.setenv("COUNTDOWN_OUT", str(tmp_path))  # leave saved results alone

    notebook = nbformat.read(ROOT / "notebooks" / f"{name}.ipynb", 4)
    nbclient.NotebookClient(
        notebook, timeout=200, resources={"metadata": {"path": str(ROOT / "notebooks")}}
    ).execute()

    for output in outputs:
        assert (tmp_path / output).is_file()


def test_readme_quotes_the_saved_results():
    results = json.loads((ROOT / "results" / "headline.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    for large, row in results["expected"].items():
        line = (f"| {large} | {row['score']:.3f} | {row['exact']:.1f}% "
                f"| {row['score_four_tiles']:.3f} |")
        assert line in readme
    assert f"{results['solvable_rounds']:,} solvable" in readme
    assert f"**{results['first_hit']['running total, guided']['≤30']:.1f}%**" in readme
    for value in results["pools"]["coprime"], results["division_loss"]["4"]:
        assert f"{value:.1f}" in readme


def test_readme_quotes_the_letters_results():
    results = json.loads(
        (ROOT / "results" / "letters_headline.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    for vowels, row in results["vowels"].items():
        line = (f"| {vowels} | {row['score']:.2f} | {row['seven_plus']:.1f}% "
                f"| {row['nine']:.1f}% |")
        assert line in readme
    for share in (*[results["vocabulary_reach"][k] for k in ("35", "50")],
                  results["endings_reach"]):
        assert f"{share:.1f}%" in readme
    assert f"{results['last_letter']['look_first']:.2f} points" in readme
