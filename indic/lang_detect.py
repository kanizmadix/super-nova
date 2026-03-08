"""
Lightweight language / script detection based on Unicode block frequency.

No model download, no heavy deps. Good enough as a fast pre-filter before
running translation or TTS. For ambiguous mixed-script input, the script
with the highest character count wins. Whitespace and punctuation are
ignored when counting.

Note: Devanagari is shared across Hindi, Marathi, Sanskrit, Nepali, etc.
The detector returns 'hi' as the conventional default for Devanagari.
Likewise 'bn' for Bengali script (also Assamese), 'ur' for Arabic-script
South Asian text. Use the AI4Bharat translator's own language tag to
disambiguate when needed.
"""

from typing import Dict, List, Tuple


# (start, end) inclusive Unicode codepoint ranges per detection bucket.
# Order matters only for tie-breaking: earlier entries win on equal counts.
UNICODE_RANGES: Dict[str, List[Tuple[int, int]]] = {
    "hi":  [(0x0900, 0x097F)],   # Devanagari (Hindi/Marathi/Sanskrit/Nepali/...)
    "bn":  [(0x0980, 0x09FF)],   # Bengali / Assamese
    "ta":  [(0x0B80, 0x0BFF)],   # Tamil
    "te":  [(0x0C00, 0x0C7F)],   # Telugu
    "kn":  [(0x0C80, 0x0CFF)],   # Kannada
    "ml":  [(0x0D00, 0x0D7F)],   # Malayalam
    "gu":  [(0x0A80, 0x0AFF)],   # Gujarati
    "pa":  [(0x0A00, 0x0A7F)],   # Gurmukhi (Punjabi)
    "or":  [(0x0B00, 0x0B7F)],   # Odia
    "ur":  [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],  # Arabic
    "mni": [(0xABC0, 0xABFF)],   # Meetei Mayek (Manipuri)
    "sat": [(0x1C50, 0x1C7F)],   # Ol Chiki (Santali)
    "en":  [(0x0041, 0x005A), (0x0061, 0x007A)],  # Basic Latin letters
}


# Map bucket -> human readable script name (for detect_script).
_SCRIPT_NAMES: Dict[str, str] = {
    "hi":  "Devanagari",
    "bn":  "Bengali",
    "ta":  "Tamil",
    "te":  "Telugu",
    "kn":  "Kannada",
    "ml":  "Malayalam",
    "gu":  "Gujarati",
    "pa":  "Gurmukhi",
    "or":  "Odia",
    "ur":  "Arabic",
    "mni": "Meetei",
    "sat": "Ol Chiki",
    "en":  "Latin",
}


def _in_ranges(cp: int, ranges: List[Tuple[int, int]]) -> bool:
    for lo, hi in ranges:
        if lo <= cp <= hi:
            return True
    return False


def _count_buckets(text: str) -> Dict[str, int]:
    counts = {k: 0 for k in UNICODE_RANGES}
    for ch in text:
        if ch.isspace() or not ch.isalpha():
            continue
        cp = ord(ch)
        for code, ranges in UNICODE_RANGES.items():
            if _in_ranges(cp, ranges):
                counts[code] += 1
                break
    return counts


def detect_language(text: str, default: str = "en") -> str:
    """Return the most likely 2-letter language code for `text`.

    Falls back to `default` when the input has no detectable letters.
    """
    if not text:
        return default
    counts = _count_buckets(text)
    best_code = max(counts, key=lambda k: counts[k])
    if counts[best_code] == 0:
        return default
    return best_code


def detect_script(text: str, default: str = "Unknown") -> str:
    """Return the dominant Unicode script name for `text`."""
    if not text:
        return default
    counts = _count_buckets(text)
    best = max(counts, key=lambda k: counts[k])
    if counts[best] == 0:
        return default
    return _SCRIPT_NAMES.get(best, default)


def script_distribution(text: str) -> Dict[str, int]:
    """Return the raw bucket counts. Useful for debugging mixed text."""
    return _count_buckets(text)

# tweak
