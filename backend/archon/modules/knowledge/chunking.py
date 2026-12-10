"""Split text into overlapping chunks of roughly `max_tokens` tokens.

Paragraphs are kept whole when they fit. Token counts are estimated from words
(1 token ~ 0.75 words), which is close enough for chunk sizing.
"""

from __future__ import annotations

import re

WORDS_PER_TOKEN = 0.75


def _words_for(tokens: int) -> int:
    return max(1, int(tokens * WORDS_PER_TOKEN))


def chunk_text(text: str, max_tokens: int = 500, overlap_tokens: int = 60) -> list[str]:
    text = text.strip()
    if not text:
        return []
    max_words = _words_for(max_tokens)
    overlap = min(_words_for(overlap_tokens), max_words - 1) if overlap_tokens else 0

    paragraphs = [p.split() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[list[str]] = []
    current: list[str] = []
    fresh = 0  # words in `current` that are not overlap carried from the previous chunk

    def flush() -> None:
        nonlocal current, fresh
        chunks.append(current)
        current = current[-overlap:] if overlap else []
        fresh = 0

    for words in paragraphs:
        if current and fresh and len(current) + len(words) > max_words:
            flush()
        # A paragraph longer than one chunk is split with a sliding window.
        while len(current) + len(words) > max_words:
            room = max_words - len(current)
            current.extend(words[:room])
            fresh += room
            words = words[room:]
            flush()
        current.extend(words)
        fresh += len(words)
    if fresh:
        chunks.append(current)
    return [" ".join(c) for c in chunks]
