"""
CLI smoke tester for the indic.* modules.

Usage:
    python -m indic.test_indic                # run all tests
    python -m indic.test_indic --module detect
    python -m indic.test_indic --module translate
    python -m indic.test_indic --module xlit
    python -m indic.test_indic --module tts
    python -m indic.test_indic --module asr

Each test prints PASS/FAIL with a timing. Tests that depend on
unavailable models print a clear "model not downloaded" message and
are counted as SKIP, not FAIL.
"""

from __future__ import annotations

import argparse
import time
import sys
from typing import Tuple


PASS = "PASS"
FAIL = "FAIL"
SKIP = "SKIP"


def _is_error_string(s: str) -> bool:
    return isinstance(s, str) and s.startswith("[") and s.endswith("]")


def _run(label: str, fn) -> Tuple[str, float, str]:
    t0 = time.time()
    try:
        result = fn()
    except Exception as e:
        dt = time.time() - t0
        return (FAIL, dt, f"exception: {e}")
    dt = time.time() - t0
    return result + (dt,) if isinstance(result, tuple) and len(result) == 2 \
        else (result if isinstance(result, tuple) else (PASS, dt, str(result)))


def _print_row(name: str, status: str, dt: float, detail: str) -> None:
    color = {"PASS": "\033[32m", "FAIL": "\033[31m", "SKIP": "\033[33m"}.get(
        status, ""
    )
    reset = "\033[0m" if color else ""
    print(f"  [{color}{status}{reset}] {name:<20} ({dt:5.2f}s)  {detail}")


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------
def test_detect() -> Tuple[str, float, str]:
    from .lang_detect import detect_language, detect_script

    t0 = time.time()
    cases = [
        ("வணக்கம்", "ta"),
        ("नमस्ते दोस्तों", "hi"),
        ("হ্যালো", "bn"),
        ("Hello world", "en"),
        ("ಕನ್ನಡ", "kn"),
    ]
    failures = []
    for text, expected in cases:
        got = detect_language(text)
        if got != expected:
            failures.append(f"{text!r}: expected {expected}, got {got}")
    dt = time.time() - t0
    if failures:
        return (FAIL, dt, "; ".join(failures))
    return (PASS, dt, f"{len(cases)} cases; script of 'வணக்கம்' = "
                       f"{detect_script('வணக்கம்')}")


def test_translate() -> Tuple[str, float, str]:
    t0 = time.time()
    try:
        from .translator import translate
    except Exception as e:
        return (FAIL, time.time() - t0, f"import failed: {e}")

    text = "Hello, how are you?"
    out_hi = translate(text, src="en", tgt="hi")
    if _is_error_string(out_hi):
        return (SKIP, time.time() - t0,
                f"en->hi unavailable: {out_hi}")
    back = translate(out_hi, src="hi", tgt="en")
    dt = time.time() - t0
    if _is_error_string(back):
        return (SKIP, dt, f"hi->en unavailable: {back}")
    return (PASS, dt, f"en->hi: {out_hi!r}  ;  back->en: {back!r}")


def test_xlit() -> Tuple[str, float, str]:
    t0 = time.time()
    try:
        from .transliterator import IndicTransliterator
    except Exception as e:
        return (FAIL, time.time() - t0, f"import failed: {e}")

    x = IndicTransliterator(languages=["hi"])
    out = x.to_indic("namaste", language="hi")
    dt = time.time() - t0
    if _is_error_string(out):
        return (SKIP, dt, f"unavailable: {out}")
    return (PASS, dt, f"namaste -> {out!r}")


def test_tts() -> Tuple[str, float, str]:
    t0 = time.time()
    try:
        from .tts import IndicTTS
    except Exception as e:
        return (FAIL, time.time() - t0, f"import failed: {e}")

    tts = IndicTTS()
    audio = tts.synthesize("नमस्ते", language="hi")
    dt = time.time() - t0
    if audio is None or audio.size == 0:
        return (SKIP, dt, "TTS unavailable (model not downloaded?)")
    return (PASS, dt, f"generated {audio.size} samples @ {tts.sample_rate}Hz")


def test_asr() -> Tuple[str, float, str]:
    """Records 3 seconds from the default mic and transcribes.
    Skips silently if no audio input device or sounddevice missing.
    """
    t0 = time.time()
    try:
        import numpy as np
        import sounddevice as sd
    except Exception as e:
        return (SKIP, time.time() - t0, f"sounddevice missing: {e}")

    try:
        from .asr import IndicASR
    except Exception as e:
        return (FAIL, time.time() - t0, f"import failed: {e}")

    sr = 16000
    duration = 3
    print(f"    [asr] recording {duration}s of audio at {sr}Hz... speak now")
    try:
        audio = sd.rec(int(duration * sr), samplerate=sr, channels=1,
                       dtype="float32")
        sd.wait()
        audio = np.asarray(audio).squeeze()
    except Exception as e:
        return (SKIP, time.time() - t0, f"recording failed: {e}")

    asr = IndicASR()
    text = asr.transcribe(audio, language="hi", sample_rate=sr)
    dt = time.time() - t0
    if _is_error_string(text):
        return (SKIP, dt, f"ASR unavailable: {text}")
    return (PASS, dt, f"transcript={text!r}")


# ----------------------------------------------------------------------
TESTS = {
    "detect":    ("Language detect", test_detect),
    "translate": ("Translation",     test_translate),
    "xlit":      ("Transliteration", test_xlit),
    "tts":       ("Text-to-Speech",  test_tts),
    "asr":       ("Speech-to-Text",  test_asr),
}


def main() -> int:
    p = argparse.ArgumentParser(
        description="Smoke tests for super-nova/indic"
    )
    p.add_argument(
        "--module",
        choices=list(TESTS.keys()) + ["all"],
        default="all",
    )
    args = p.parse_args()

    selected = list(TESTS.keys()) if args.module == "all" else [args.module]

    print(f"super-nova/indic smoke tests  ({len(selected)} module(s))")
    print("-" * 72)

    summary = {PASS: 0, FAIL: 0, SKIP: 0}
    for key in selected:
        name, fn = TESTS[key]
        try:
            status, dt, detail = fn()
        except Exception as e:
            status, dt, detail = FAIL, 0.0, f"unexpected error: {e}"
        _print_row(name, status, dt, detail)
        summary[status] = summary.get(status, 0) + 1

    print("-" * 72)
    print(
        f"summary: {summary[PASS]} passed, "
        f"{summary[FAIL]} failed, "
        f"{summary[SKIP]} skipped"
    )
    return 0 if summary[FAIL] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
