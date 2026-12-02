"""Generated personal names.

These are not NameGen.dbc rows and not Blizzard names. They exist so a settlement
is not a list of "Guard 4". Import a name list to replace them.
"""

from __future__ import annotations

import random

ONSETS = ("br", "k", "s", "t", "v", "m", "n", "l", "r", "sh", "th", "z", "d", "f")
VOWELS = ("a", "e", "i", "o", "u", "ae", "ei")
CODAS = ("n", "l", "r", "s", "th", "m", "sh", "")


def person(rng: random.Random, brief: str) -> str:
    roots = [w for w in _words(brief) if w[:1].isalpha() and len(w) > 3][:4]
    if roots and rng.random() < 0.35:
        root = roots[rng.randrange(len(roots))].capitalize()
        return root[:6] + rng.choice(VOWELS) + rng.choice(CODAS)
    return (
        rng.choice(ONSETS) + rng.choice(VOWELS) + rng.choice(CODAS)
        + rng.choice(VOWELS) + rng.choice(("n", "l", "r", "s"))
    ).capitalize()


def place(rng: random.Random, brief: str, fallback: str) -> str:
    words = _words(brief)
    if words:
        return f"{words[0].capitalize()} {fallback}"
    return fallback


def _words(brief: str) -> list[str]:
    raw = []
    for token in brief.replace(",", " ").replace(".", " ").split():
        word = "".join(ch for ch in token if ch.isalpha() or ch == "'")
        if len(word) > 3 and word.lower() not in {"that", "this", "with", "from", "their", "they", "have", "been", "into", "your"}:
            raw.append(word)
    return raw
