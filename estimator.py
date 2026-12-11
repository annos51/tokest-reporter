"""Token count heuristics for the tokest reporter.

Every model is a pure function of the input text: no tokenizer downloads,
no network calls, no hidden state. That keeps runs reproducible and makes
two reports diffable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List

WORD_RE = re.compile(r"[A-Za-z0-9_]+")
DEFAULT_MODEL = "heuristic-v1"
READ_LIMIT = 2_000_000


@dataclass(frozen=True)
class Estimate:
    """One estimate for one blob of text."""

    model: str
    tokens: int
    chars: int
    words: int

    def as_dict(self) -> dict:
        return {
            "model": self.model,
            "tokens": self.tokens,
            "chars": self.chars,
            "words": self.words,
        }


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def count_chars(text: str) -> int:
    return len(text)


def _ceil_div(value: int, divisor: int) -> int:
    if value <= 0:
        return 0
    return -(-value // divisor)


def heuristic_v1(text: str) -> int:
    """Four characters per token, never fewer tokens than words."""
    if not text:
        return 0
    return max(_ceil_div(len(text), 4), count_words(text))


def heuristic_v2(text: str) -> int:
    """Word count plus a penalty for identifiers longer than six characters."""
    total = 0
    for word in WORD_RE.findall(text):
        total += 1 + max(0, (len(word) - 6) // 4)
    return total


def chars_model(text: str) -> int:
    return len(text)


MODELS: Dict[str, Callable[[str], int]] = {
    "heuristic-v1": heuristic_v1,
    "heuristic-v2": heuristic_v2,
    "chars": chars_model,
    "words": count_words,
}


def model_names() -> List[str]:
    return sorted(MODELS)


def resolve_model(name: str) -> Callable[[str], int]:
    try:
        return MODELS[name]
    except KeyError:
        raise KeyError(f"unknown model: {name}") from None


def estimate(text: str, model: str = DEFAULT_MODEL) -> Estimate:
    counter = resolve_model(model)
    return Estimate(
        model=model,
        tokens=counter(text),
        chars=count_chars(text),
        words=count_words(text),
    )


def read_text(path: Path, limit: int = READ_LIMIT) -> str:
    return path.read_bytes()[:limit].decode("utf-8", errors="replace")


def estimate_file(path: Path, model: str = DEFAULT_MODEL) -> Estimate:
    return estimate(read_text(path), model=model)
