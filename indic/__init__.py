"""
super-nova.indic
================

Multilingual support for 22 Indian languages via AI4Bharat models.

Modules
-------
- languages       : Language code registry + ISO mappings
- translator      : IndicTrans2 (en<->indic) translation
- asr             : AI4Bharat ASR (IndicConformer / IndicWhisper)
- tts             : Indic-Parler-TTS speech synthesis
- transliterator  : IndicXlit (Roman <-> Indic scripts)
- lang_detect     : Unicode-block based language detection
- test_indic      : CLI smoke tester

Design principles
-----------------
1. Lazy loading -- models load on first use, never at import time.
2. Memory efficient -- distilled 200M models by default.
3. CPU-first -- works without GPU; auto-detects CUDA.
4. Honest fallbacks -- failures return clear error strings.

All heavy imports (torch, transformers, parler_tts, etc.) are deferred
into the relevant `_load()` methods so simply importing this package
is cheap and never triggers a model download.
"""

from .languages import LANGUAGES, get_language, list_languages
from .lang_detect import detect_language, detect_script

__all__ = [
    "LANGUAGES",
    "get_language",
    "list_languages",
    "detect_language",
    "detect_script",
]

__version__ = "0.1.0"
