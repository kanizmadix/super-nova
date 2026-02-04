"""
Smart TTS router.

speak(text, language='en') sends English to the existing pyttsx3/say backend,
and Indic languages to indic.tts (Parler-TTS). If indic.tts is missing or
fails, falls back to macOS `say` with a per-language voice when available.
"""

from __future__ import annotations

import platform
import subprocess
import sys
from typing import Optional


_indic_tts = None
_indic_failed = False  # Once we know the indic backend can't load, stop retrying.


# macOS voices that ship with Big Sur+ and support several Indian languages.
# These are best-effort: not every voice is installed on every system.
_MACOS_VOICE_MAP = {
    "hi": "Lekha",     # Hindi
    "ta": "Kanya",     # Tamil
    "te": "Geeta",     # Telugu (varies by macOS version)
    "ml": "Veena",     # Malayalam
    "kn": "Veena",     # No native; pick something readable
    "bn": "Sangeeta",
    "mr": "Lekha",
    "gu": "Lekha",
    "pa": "Lekha",
}


def _ensure_indic_tts():
    """Lazy-load IndicTTS once. Returns instance or None."""
    global _indic_tts, _indic_failed
    if _indic_failed:
        return None
    if _indic_tts is not None:
        return _indic_tts
    try:
        from indic.tts import IndicTTS  # type: ignore
    except ImportError:
        _indic_failed = True
        return None
    except Exception as e:
        print(f"[multi_tts] indic.tts import failed: {e}", file=sys.stderr)
        _indic_failed = True
        return None
    try:
        print("📥 Loading IndicTTS (first-time download may take a while)...",
              flush=True)
        _indic_tts = IndicTTS()
    except Exception as e:
        print(f"[multi_tts] IndicTTS init failed: {e}", file=sys.stderr)
        _indic_failed = True
        return None
    return _indic_tts


def _macos_say(text: str, language: str, blocking: bool) -> bool:
    """Speak via macOS `say` with a language-appropriate voice."""
    if platform.system() != "Darwin":
        return False
    voice = _MACOS_VOICE_MAP.get(language)
    cmd = ["say"]
    if voice:
        cmd += ["-v", voice]
    cmd.append(text)
    try:
        if blocking:
            subprocess.run(cmd, check=False, timeout=60)
        else:
            subprocess.Popen(cmd)
        return True
    except FileNotFoundError:
        return False
    except Exception as e:
        print(f"[multi_tts] `say` error: {e}", file=sys.stderr)
        return False


def speak(text: str, language: str = "en", blocking: bool = True) -> None:
    """Speak `text` in the given language code.

    English -> engine.tts.speak (pyttsx3 / `say` fallback).
    Other   -> indic.tts.IndicTTS, with macOS `say` as a fallback.
    """
    if not text:
        return
    lang = (language or "en").strip().lower()

    # English path: delegate to the existing English TTS.
    if lang == "en":
        try:
            from engine.tts import speak as english_speak  # type: ignore
            english_speak(text, blocking=blocking)
        except Exception as e:
            print(f"[multi_tts] english speak failed: {e}", file=sys.stderr)
            _macos_say(text, "en", blocking=blocking)
        return

    # Indic path: print so the user always sees the line.
    print(f"🔊 Nova [{lang}]: {text}", flush=True)

    # 1) Try the dedicated IndicTTS.
    backend = _ensure_indic_tts()
    if backend is not None:
        try:
            backend.speak(text, language=lang)
            return
        except TypeError:
            try:
                backend.speak(text)
                return
            except Exception as e:
                print(f"[multi_tts] IndicTTS speak failed: {e}", file=sys.stderr)
        except Exception as e:
            print(f"[multi_tts] IndicTTS speak failed: {e}", file=sys.stderr)
            print("[multi_tts] falling back to macOS `say`.", file=sys.stderr)

    # 2) Fallback: macOS `say` with a per-language voice (if available).
    if _macos_say(text, lang, blocking=blocking):
        return

    print("[multi_tts] No working TTS backend; printed instead.", file=sys.stderr)
