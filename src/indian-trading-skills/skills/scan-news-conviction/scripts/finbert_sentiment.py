"""Local FinBERT headline sentiment (no API, no tokens).

Model: ProsusAI/finbert (Hugging Face), downloaded once to the HF cache and
run on CPU. Labels map positive -> Bullish, negative -> Bearish,
neutral -> Neutral. Low-confidence directional calls become Neutral.

If transformers/torch or the model cannot load, `available()` is False and
callers fall back to the keyword classifier.
"""

from __future__ import annotations

import os
from typing import Optional

MODEL_NAME = os.environ.get("FINBERT_MODEL", "ProsusAI/finbert")
# Directional label must reach this probability, else Neutral.
MIN_CONFIDENCE = float(os.environ.get("FINBERT_MIN_CONFIDENCE", "0.60"))
MAX_TEXT_CHARS = 512
_LABELS = {"positive": "Bullish", "negative": "Bearish", "neutral": "Neutral"}

_pipe = None
_load_error: Optional[str] = None
_cache: dict[str, str] = {}


def _load():
    global _pipe, _load_error
    if _pipe is not None or _load_error is not None:
        return _pipe
    try:
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        from transformers import pipeline  # noqa: WPS433

        _pipe = pipeline(
            "text-classification",
            model=MODEL_NAME,
            tokenizer=MODEL_NAME,
            device=-1,
            truncation=True,
            max_length=128,
        )
    except Exception as exc:  # pragma: no cover - environment dependent
        _load_error = f"{type(exc).__name__}: {exc}"
        _pipe = None
    return _pipe


def available() -> bool:
    return _load() is not None


def load_error() -> Optional[str]:
    _load()
    return _load_error


def _key(title: str) -> str:
    return " ".join(str(title or "").split())[:MAX_TEXT_CHARS]


def _to_label(result: dict) -> str:
    label = _LABELS.get(str(result.get("label") or "").lower(), "Neutral")
    if label != "Neutral" and float(result.get("score") or 0.0) < MIN_CONFIDENCE:
        return "Neutral"
    return label


def classify_many(titles: list[str], batch_size: int = 32) -> list[Optional[str]]:
    """Return Bullish/Bearish/Neutral per title; None for every title if the model is unavailable."""
    pipe = _load()
    if pipe is None:
        return [None] * len(titles)
    keys = [_key(t) for t in titles]
    todo = sorted({k for k in keys if k and k not in _cache})
    for start in range(0, len(todo), batch_size):
        chunk = todo[start : start + batch_size]
        for text, res in zip(chunk, pipe(chunk, batch_size=batch_size)):
            _cache[text] = _to_label(res)
    return [(_cache.get(k) if k else "Neutral") for k in keys]


def classify(title: str) -> Optional[str]:
    return classify_many([title])[0]
