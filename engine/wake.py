"""Wake-word detection."""

from __future__ import annotations

import re

# Order matters: longer phrases first.
WAKE_PHRASES = [
    "hey nova",
    "hi nova",
    "ok nova",
    "okay nova",
    "nova",
]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def has_wake_word(text: str) -> tuple[bool, str]:
    """Detect wake word.

    Returns:
        (matched, command_after_wake_word)
        - If text starts with a wake phrase: returns (True, rest)
        - If wake phrase appears in middle: returns (True, text_after_phrase)
        - If no wake word: returns (False, "")
    """
    if not text:
        return (False, "")
    t = _normalize(text)
    # Allow pauses in the wake phrase without rewriting the command.
    for phrase in WAKE_PHRASES:
        pattern = r"\b" + r"[\W_]+".join(map(re.escape, phrase.split())) + r"\b"
        m = re.search(pattern, t)
        if m:
            after = t[m.end():].strip()
            # Strip filler punctuation/leading commas
            after = after.lstrip(",.! ?-:;")
            return (True, after)
    return (False, "")
