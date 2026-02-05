"""
Multilingual command handlers for Nova.

This module exposes:
    - command handler functions used by the action engine
    - a MULTILINGUAL_PATTERNS list of (compiled_regex, handler) tuples
    - a register_multilingual_patterns(patterns_list) helper that the host
      action engine can call to extend its own pattern table

All indic.* dependencies are SOFT imported. If the indic stack is missing,
each handler returns a graceful notice instead of crashing.
"""

from __future__ import annotations

import re
from typing import Callable, List, Optional, Tuple


# -----------------------------------------------------------------------------
# Session state
# -----------------------------------------------------------------------------
_session = {
    "language": "en",     # currently active spoken language (short code)
    "translator": None,   # cached translator instance, if any
}


def get_active_language() -> str:
    """Return the currently active language short code (e.g. 'en', 'hi')."""
    return _session.get("language", "en")


def set_active_language(code: str) -> None:
    """Set the currently active spoken language by short code."""
    if not code:
        return
    _session["language"] = str(code).strip().lower()


# -----------------------------------------------------------------------------
# Soft helpers around indic.*
# -----------------------------------------------------------------------------
def _resolve_lang(name_or_code: str) -> Optional[dict]:
    """Resolve a user-supplied language to its language record.

    Tries indic.languages.get_language; returns None on miss / import error.
    """
    if not name_or_code:
        return None
    try:
        from indic.languages import get_language  # type: ignore
    except Exception:
        return None
    try:
        return get_language(name_or_code.strip())
    except Exception:
        return None


def _do_translate(text: str, src_code: str, tgt_code: str) -> Tuple[bool, str]:
    """Try to translate text src->tgt. Returns (ok, message_or_text)."""
    try:
        from indic.translator import translate  # type: ignore
    except ImportError:
        return False, (
            "Multilingual support is not installed. "
            "Run: pip install -r indic_requirements.txt"
        )
    except Exception as e:
        return False, f"Translator unavailable: {e}"
    try:
        out = translate(text, src=src_code, tgt=tgt_code)
        return True, out
    except Exception as e:
        return False, f"Translation failed: {e}"


# -----------------------------------------------------------------------------
# Command handlers
# -----------------------------------------------------------------------------
def translate_command(text: str, target_lang: str) -> str:
    """Handler for 'translate <text> to <language>' (assumed src=en)."""
    if not text or not target_lang:
        return "What should I translate, and to which language?"
    lang = _resolve_lang(target_lang)
    if not lang:
        return f"I don't recognize the language {target_lang}"
    ok, result = _do_translate(text.strip().rstrip(".!?"), "en", lang["code"])
    if not ok:
        return result
    return f"In {lang['name']}: {result}"


def translate_bidirectional(text: str, src: str, tgt: str) -> str:
    """Handler for 'translate <text> from <src> to <tgt>'."""
    src_l = _resolve_lang(src)
    tgt_l = _resolve_lang(tgt)
    if not src_l:
        return f"I don't recognize the source language {src}"
    if not tgt_l:
        return f"I don't recognize the target language {tgt}"
    ok, result = _do_translate(text.strip().rstrip(".!?"), src_l["code"], tgt_l["code"])
    if not ok:
        return result
    return f"From {src_l['name']} to {tgt_l['name']}: {result}"


def meaning_in_english(text: str) -> str:
    """Handler for 'what does <text> mean in english'."""
    if not text:
        return "What word or phrase should I look up?"
    # Detect source language; fall back to Hindi as a sensible default for Indic input.
    src_code = "hi"
    try:
        from indic.lang_detect import detect_language  # type: ignore
        detected = detect_language(text)
        if detected:
            src_code = detected
    except Exception:
        pass
    ok, result = _do_translate(text.strip().rstrip(".!?"), src_code, "en")
    if not ok:
        return result
    return f"In English: {result}"


def transliterate_command(text: str, target_lang: str) -> str:
    """Handler for 'transliterate <text> to <language>'."""
    if not text or not target_lang:
        return "What should I transliterate, and to which script?"
    lang = _resolve_lang(target_lang)
    if not lang:
        return f"I don't recognize the language {target_lang}"
    try:
        from indic.transliterator import transliterate  # type: ignore
    except ImportError:
        return (
            "Transliteration support is not installed. "
            "Run: pip install -r indic_requirements.txt"
        )
    except Exception as e:
        return f"Transliterator unavailable: {e}"
    try:
        out = transliterate(text.strip().rstrip(".!?"), tgt=lang["code"])
        return f"In {lang['script']} script: {out}"
    except Exception as e:
        return f"Transliteration failed: {e}"


def say_in_language(text: str, target_lang: str) -> str:
    """Handler for 'say <text> in <language>'.

    Translates text to the target language and speaks it through the
    multilingual TTS router. Returns a short status string.
    """
    if not text or not target_lang:
        return "What should I say, and in which language?"
    lang = _resolve_lang(target_lang)
    if not lang:
        return f"I don't recognize the language {target_lang}"

    if lang["code"] == "en":
        spoken = text
    else:
        ok, result = _do_translate(text.strip().rstrip(".!?"), "en", lang["code"])
        if not ok:
            return result
        spoken = result

    # Best-effort: speak via the multi_tts router (non-blocking).
    try:
        from engine.multi_tts import speak as multi_speak  # type: ignore
        multi_speak(spoken, language=lang["code"], blocking=False)
    except Exception as e:
        return f"({lang['name']}) {spoken}  [tts unavailable: {e}]"

    return f"({lang['name']}) {spoken}"


def switch_language(target_lang: str) -> str:
    """Handler for 'switch to <lang>' / 'speak in <lang>' / 'respond in <lang>'."""
    if not target_lang:
        return "Which language should I switch to?"
    lang = _resolve_lang(target_lang)
    if not lang:
        return f"I don't recognize the language {target_lang}"
    set_active_language(lang["code"])
    return f"Okay, I'll respond in {lang['name']} from now on."


def list_languages_command(*_unused) -> str:
    """Handler for 'what languages do you speak'."""
    try:
        from indic.languages import LANGUAGES  # type: ignore
        names = [info["name"] for info in LANGUAGES.values()]
        if not names:
            return "I currently speak English."
        head = ", ".join(names[:-1])
        tail = names[-1]
        return f"I can work with {head}, and {tail}."
    except Exception:
        return (
            "I currently speak English. Install the indic package to enable "
            "Hindi, Tamil, Telugu, Bengali and other Indian languages."
        )


# -----------------------------------------------------------------------------
# Pattern table (mirrors the shape used by actions.PATTERNS)
# -----------------------------------------------------------------------------
# Each entry: (compiled_regex, handler).
# Handlers receive the regex match groups in order, matching actions.handle_command.
MULTILINGUAL_PATTERNS: List[Tuple[re.Pattern, Callable[..., str]]] = [
    # Capabilities — keep first so it isn't swallowed by a broader rule.
    (re.compile(r"\bwhat languages do you speak\b|\blist (?:supported )?languages\b"),
     list_languages_command),

    # Switch / set active language.
    (re.compile(r"\b(?:switch to|speak in|respond in)\s+([a-zA-Z-￿]+)\b"),
     lambda lang: switch_language(lang)),

    # Bidirectional translate: "translate X from SRC to TGT"
    (re.compile(r"\btranslate\s+(.+?)\s+from\s+([a-zA-Z-￿]+)\s+to\s+([a-zA-Z-￿]+)\b"),
     lambda text, src, tgt: translate_bidirectional(text, src, tgt)),

    # English -> target translate: "translate X to LANG"
    (re.compile(r"\btranslate\s+(.+?)\s+(?:to|into|in)\s+([a-zA-Z-￿]+)\b"),
     lambda text, lang: translate_command(text, lang)),

    # Meaning in English: "what does X mean in english"
    (re.compile(r"\bwhat does\s+(.+?)\s+mean(?:\s+in\s+english)?\b"),
     lambda text: meaning_in_english(text)),

    # Transliteration: "transliterate X to LANG"
    (re.compile(r"\btransliterate\s+(.+?)\s+(?:to|into|in)\s+([a-zA-Z-￿]+)\b"),
     lambda text, lang: transliterate_command(text, lang)),

    # Say + translate + speak: "say X in LANG"
    (re.compile(r"\bsay\s+(.+?)\s+in\s+([a-zA-Z-￿]+)\b"),
     lambda text, lang: say_in_language(text, lang)),
]


def register_multilingual_patterns(patterns_list: list) -> int:
    """Append MULTILINGUAL_PATTERNS to an external pattern list in-place.

    The host action engine calls this with its own PATTERNS list. Returns
    the number of patterns added. Inserts at the front so multilingual
    rules take precedence over broader English fallbacks.
    """
    if not isinstance(patterns_list, list):
        raise TypeError("patterns_list must be a list")
    # Insert at the front to win over generic patterns like 'open ...'
    for i, entry in enumerate(MULTILINGUAL_PATTERNS):
        patterns_list.insert(i, entry)
    return len(MULTILINGUAL_PATTERNS)
