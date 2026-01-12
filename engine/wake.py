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
    # strip punctuation around the phrase
    t_stripped = re.sub(r"[^\w\s']", " ", t)
    t_stripped = re.sub(r"\s+", " ", t_stripped).strip()

    for phrase in WAKE_PHRASES:
        # Match as a whole-word phrase
        pattern = r"\b" + re.escape(phrase) + r"\b"
        m = re.search(pattern, t_stripped)
        if m:
            after = t_stripped[m.end():].strip()
            # Strip filler punctuation/leading commas
            after = after.lstrip(",.! ?-:;")
            return (True, after)
    return (False, "")
