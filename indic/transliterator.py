"""Roman <-> Indic transliterator."""

try:
    from indic_transliteration.sanscript import transliterate, ITRANS, DEVANAGARI
    HAS = True
except ImportError:
    HAS = False


def roman_to_indic(text, lang="hi"):
    if HAS:
        return transliterate(text, ITRANS, DEVANAGARI)
    return text
