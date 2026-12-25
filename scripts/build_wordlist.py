"""Rebuild the letters-round word list from SCOWL 2020.12.07.

    apt-get download scowl=2020.12.07-2 && dpkg-deb -x scowl_*.deb scowl
    python scripts/build_wordlist.py scowl/usr/share/dict/scowl

Each line of the output is a word and the smallest SCOWL "size" that lists it:
low numbers are common words, high numbers are rarer ones.
"""
import gzip
import re
import sys
from pathlib import Path

SPELLINGS = ("english", "british", "british_z")  # shared, -ise and -ize; no American
LEVELS = (10, 20, 35, 40, 50, 55, 60, 70)
WORD = re.compile(r"[a-z]{2,9}")  # drops capitals, apostrophes, hyphens and accents
OUTPUT = Path(__file__).resolve().parents[1] / "countdown/letters/data/words.txt.gz"


def build(source: Path) -> dict:
    words = {}
    for level in LEVELS:  # ascending, so the first level seen is the smallest
        for spelling in SPELLINGS:
            text = (source / f"{spelling}-words.{level}").read_text(encoding="latin-1")
            for word in text.split():
                if WORD.fullmatch(word):
                    words.setdefault(word, level)
    return words


if __name__ == "__main__":
    words = build(Path(sys.argv[1]))
    lines = "".join(f"{word} {level}\n" for word, level in sorted(words.items()))
    OUTPUT.write_bytes(gzip.compress(lines.encode("ascii"), 9, mtime=0))
    print(f"{len(words):,} words written to {OUTPUT}")
