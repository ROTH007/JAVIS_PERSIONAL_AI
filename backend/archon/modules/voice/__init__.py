"""Voice: what is worth saying aloud. The engines live in adapters/speech."""

import re

MAX_SPOKEN_CHARS = 2000
PART_CHARS = 220
_SENTENCE_END = re.compile(r"(?<=[.!?])(?<!e\.g\.)(?<!i\.e\.)\s+")
_REPLACEMENTS = (
    (re.compile(r"```.*?(?:```|$)", re.DOTALL), " Code is on screen. "),
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),  # markdown link: keep the words
    (re.compile(r"https?://\S+"), "a link"),
    (re.compile(r"^\s{0,3}(?:#{1,6}|>|[-*+]|\d+\.)\s+", re.MULTILINE), ""),
    (re.compile(r"[*_`~|]+"), ""),
    (re.compile(r"°C\b"), " degrees"),
    (re.compile(r"\bkm/h\b"), "kilometres per hour"),
    (re.compile(r"[\U0001F000-\U0001FAFF☀-➿️]"), ""),
)


def speakable(text: str) -> str:
    """Strip formatting a voice would read out literally, and keep it reasonably short."""
    for pattern, replacement in _REPLACEMENTS:
        text = pattern.sub(replacement, text)
    # Each line becomes a sentence, so list items do not run together.
    lines = (line.strip() for line in text.splitlines())
    text = " ".join(line if line[-1] in ".!?:;," else f"{line}." for line in lines if line)
    text = " ".join(text.split())
    if len(text) <= MAX_SPOKEN_CHARS:
        return text
    cut = text[:MAX_SPOKEN_CHARS]
    end = max(cut.rfind(mark) for mark in ".!?")
    return f"{cut[: end + 1] if end > 0 else cut} The rest is on screen."


def speech_parts(text: str) -> list[str]:
    """What to say, a sentence at a time, so playing starts before the whole reply is synthesised.

    Sentences are not grouped: a large piece after a short one would leave an audible gap.
    """
    sentences: list[str] = []
    for sentence in _SENTENCE_END.split(speakable(text)):
        while len(sentence) > PART_CHARS:
            # A very long sentence breaks at a comma, or failing that a space.
            cut = sentence.rfind(", ", 0, PART_CHARS) + 1 or sentence.rfind(" ", 0, PART_CHARS)
            cut = cut if cut > 0 else PART_CHARS
            sentences.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if sentence:
            sentences.append(sentence)
    return sentences
