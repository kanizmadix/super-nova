#!/usr/bin/env python3
"""
Interactive CLI demo for Nova's multilingual features.

No microphone required — everything is keyboard driven. Each option prompts
for input, exercises the relevant module, and prints the result. Heavy
models are loaded lazily on first use; expect a 30-60s pause the first time
you trigger Indic ASR / TTS / translation.
"""

from __future__ import annotations

import os
import sys
import traceback


_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


MENU = """
🌐 Nova Indic Demo
Choose a feature:
  1. Translate (English ↔ Indian languages)
  2. Transliterate (Roman ↔ Devanagari etc.)
  3. Detect language of text
  4. Test Indic TTS (synthesize & play)
  5. Multilingual command ("say hello in Tamil")
  6. List supported languages
  7. Currency conversion
  8. Time in city
  9. Number to words
  q. Quit
> """


def _pause_after_load(label: str) -> None:
    print(f"⏳ {label} (model loading, this takes ~30s on first call)")


def _option_translate() -> None:
    text = input("Text to translate: ").strip()
    src = input("Source language (code or name, default 'en'): ").strip() or "en"
    tgt = input("Target language (code or name): ").strip()
    if not text or not tgt:
        print("Need both text and target language.")
        return
    try:
        from indic.languages import get_language
        from indic.translator import translate
    except ImportError as e:
        print(f"Multilingual support not installed: {e}")
        return
    s_l = get_language(src)
    t_l = get_language(tgt)
    if not s_l or not t_l:
        print("Unknown language.")
        return
    _pause_after_load("Translating")
    try:
        out = translate(text, src=s_l["code"], tgt=t_l["code"])
        print(f"→ ({t_l['name']}) {out}")
    except Exception as e:
        print(f"Translate failed: {e}")


def _option_transliterate() -> None:
    text = input("Text to transliterate: ").strip()
    tgt = input("Target language (code or name): ").strip()
    if not text or not tgt:
        print("Need both text and target language.")
        return
    try:
        from indic.languages import get_language
        from indic.transliterator import transliterate
    except ImportError as e:
        print(f"Transliteration not installed: {e}")
        return
    t_l = get_language(tgt)
    if not t_l:
        print("Unknown language.")
        return
    _pause_after_load("Transliterating")
    try:
        out = transliterate(text, tgt=t_l["code"])
        print(f"→ ({t_l['script']}) {out}")
    except Exception as e:
        print(f"Transliteration failed: {e}")


def _option_detect() -> None:
    text = input("Text to detect: ").strip()
    if not text:
        return
    try:
        from indic.lang_detect import detect_language
    except ImportError as e:
        print(f"Language detection not installed: {e}")
        return
    try:
        code = detect_language(text)
        print(f"Detected: {code}")
    except Exception as e:
        print(f"Detection failed: {e}")


def _option_tts() -> None:
    text = input("Text to speak: ").strip()
    lang = input("Language code (e.g. hi, ta, te): ").strip() or "hi"
    if not text:
        return
    _pause_after_load("Loading TTS")
    try:
        from engine.multi_tts import speak
        speak(text, language=lang, blocking=True)
        print("(spoken)")
    except Exception as e:
        print(f"TTS failed: {e}")
        traceback.print_exc()


def _option_command() -> None:
    cmd = input("Multilingual command (e.g. 'say hello in Tamil'): ").strip()
    if not cmd:
        return
    try:
        # Make sure multilingual patterns are registered before dispatch.
        import actions
        from skills.multilingual import register_multilingual_patterns
        register_multilingual_patterns(actions.PATTERNS)
        print("→", actions.handle_command(cmd))
    except Exception as e:
        print(f"Command failed: {e}")
        traceback.print_exc()


def _option_list_languages() -> None:
    try:
        from indic.languages import list_languages
        print(list_languages())
    except Exception as e:
        print(f"Could not list languages: {e}")


def _option_currency() -> None:
    raw = input("Amount and currencies (e.g. '100 USD INR'): ").strip().split()
    if len(raw) < 3:
        print("Format: <amount> <from> <to>")
        return
    try:
        from skills.language import currency_convert
        print("→", currency_convert(float(raw[0]), raw[1], raw[2]))
    except Exception as e:
        print(f"Convert failed: {e}")


def _option_time_city() -> None:
    city = input("City: ").strip()
    if not city:
        return
    try:
        from skills.language import time_in_city
        print("→", time_in_city(city))
    except Exception as e:
        print(f"Time lookup failed: {e}")


def _option_number_words() -> None:
    n = input("Integer: ").strip()
    lang = input("Language (en/hi): ").strip() or "en"
    if not n:
        return
    try:
        from skills.language import number_to_words
        print("→", number_to_words(n, language=lang))
    except Exception as e:
        print(f"Number-to-words failed: {e}")


_DISPATCH = {
    "1": _option_translate,
    "2": _option_transliterate,
    "3": _option_detect,
    "4": _option_tts,
    "5": _option_command,
    "6": _option_list_languages,
    "7": _option_currency,
    "8": _option_time_city,
    "9": _option_number_words,
}


def main() -> int:
    print("🌐 Welcome to the Nova Indic demo. Heavy models load on first use.")
    while True:
        try:
            choice = input(MENU).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if choice in ("q", "quit", "exit"):
            return 0
        fn = _DISPATCH.get(choice)
        if not fn:
            print("Unknown option.")
            continue
        try:
            fn()
        except Exception as e:
            print(f"⚠️  Unhandled error: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    raise SystemExit(main())
