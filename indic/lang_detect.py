"""Language detector via unicode ranges."""
RANGES = {
    "hi": (0x0900, 0x097F),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
    "bn": (0x0980, 0x09FF),
}


def detect(text: str) -> str:
    for ch in text:
        cp = ord(ch)
        for lang, (lo, hi) in RANGES.items():
            if lo <= cp <= hi:
                return lang
    return "en"
