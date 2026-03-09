"""
IndicXlit transliteration wrapper (Roman <-> Indic scripts).

Backend:  ai4bharat-transliteration (XlitEngine)
    pip install ai4bharat-transliteration

Two engines are kept under the hood:
    - one configured for src_script_type='en'   (Roman -> Indic)
    - one configured for src_script_type='indic' (Indic -> Roman)

Both engines load lazily.

Example
-------
    from indic.transliterator import IndicTransliterator
    x = IndicTransliterator()
    x.to_indic("namaste", language="hi")   # -> "नमस्ते"
    x.to_roman("नमस्ते", language="hi")    # -> "namaste"
"""

from typing import Optional, List

from .languages import get_language


class IndicTransliterator:
    """Lazy wrapper around AI4Bharat XlitEngine."""

    def __init__(self, languages: Optional[List[str]] = None, beam_width: int = 4):
        """
        Args:
            languages: optional whitelist of short codes ('hi', 'ta', ...)
                       to limit memory. None loads all.
            beam_width: beam width for the underlying transformer search.
        """
        self.languages = languages
        self.beam_width = beam_width
        self._en_engine = None   # roman -> indic
        self._indic_engine = None  # indic -> roman
        self._load_error: Optional[str] = None

    # ------------------------------------------------------------------
    def _import_engine(self):
        try:
            from ai4bharat.transliteration import XlitEngine  # type: ignore
            return XlitEngine
        except Exception as e:
            self._load_error = (
                f"ai4bharat-transliteration not installed: {e}. "
                "Run: pip install ai4bharat-transliteration"
            )
            return None

    def _load_en(self) -> bool:
        if self._en_engine is not None:
            return True
        Engine = self._import_engine()
        if Engine is None:
            return False
        try:
            kwargs = dict(beam_width=self.beam_width, src_script_type="en")
            if self.languages:
                kwargs["lang_code"] = self.languages
            self._en_engine = Engine(**kwargs)
            return True
        except Exception as e:
            self._load_error = f"failed to load en->indic engine: {e}"
            return False

    def _load_indic(self) -> bool:
        if self._indic_engine is not None:
            return True
        Engine = self._import_engine()
        if Engine is None:
            return False
        try:
            kwargs = dict(beam_width=self.beam_width, src_script_type="indic")
            if self.languages:
                kwargs["lang_code"] = self.languages
            self._indic_engine = Engine(**kwargs)
            return True
        except Exception as e:
            self._load_error = f"failed to load indic->en engine: {e}"
            return False

    # ------------------------------------------------------------------
    def to_indic(self, text: str, language: str = "hi") -> str:
        """Roman script -> native Indic script. Returns the top suggestion."""
        if not text or not text.strip():
            return ""
        if not self._load_en():
            return f"[transliterator unavailable: {self._load_error}]"

        info = get_language(language)
        if info is None:
            return f"[unknown language: {language}]"
        lang = info["code"]

        try:
            # XlitEngine API: translit_word returns {lang: [candidates...]}
            # or translit_sentence for full sentences.
            if " " in text.strip():
                out = self._en_engine.translit_sentence(text, lang_code=lang)
            else:
                out = self._en_engine.translit_word(text, lang_code=lang, topk=1)

            return _extract_top(out, lang)
        except Exception as e:
            return f"[transliteration failed: {e}]"

    def to_roman(self, text: str, language: str = "hi") -> str:
        """Indic script -> Roman script. Returns the top suggestion."""
        if not text or not text.strip():
            return ""
        if not self._load_indic():
            return f"[transliterator unavailable: {self._load_error}]"

        info = get_language(language)
        if info is None:
            return f"[unknown language: {language}]"
        lang = info["code"]

        try:
            if " " in text.strip():
                out = self._indic_engine.translit_sentence(text, lang_code=lang)
            else:
                out = self._indic_engine.translit_word(text, lang_code=lang, topk=1)
            return _extract_top(out, lang)
        except Exception as e:
            return f"[transliteration failed: {e}]"


# ----------------------------------------------------------------------
def _extract_top(result, lang: str) -> str:
    """XlitEngine returns either a string (sentence mode) or
    a {lang: [top_k_candidates]} dict (word mode). Normalize both."""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        if lang in result and result[lang]:
            cand = result[lang]
            if isinstance(cand, list) and cand:
                return cand[0]
            return str(cand)
        # take first non-empty value
        for v in result.values():
            if isinstance(v, list) and v:
                return v[0]
            if isinstance(v, str) and v:
                return v
    if isinstance(result, list) and result:
        return result[0]
    return str(result)


# Module-level singleton
_default: Optional[IndicTransliterator] = None


def to_indic(text: str, language: str = "hi") -> str:
    global _default
    if _default is None:
        _default = IndicTransliterator()
    return _default.to_indic(text, language)


def to_roman(text: str, language: str = "hi") -> str:
    global _default
    if _default is None:
        _default = IndicTransliterator()
    return _default.to_roman(text, language)

# tweak
