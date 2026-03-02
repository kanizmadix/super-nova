"""Text-to-speech: pyttsx3 with macOS `say` fallback."""

from __future__ import annotations

import platform
import subprocess
import sys
import threading

_engine = None
_engine_lock = threading.Lock()
_engine_broken = False


def _try_init_pyttsx3():
    """Try to init pyttsx3 once. Returns engine or None."""
    global _engine, _engine_broken
    if _engine_broken:
        return None
    if _engine is not None:
        return _engine
    with _engine_lock:
        if _engine is not None:
            return _engine
        if _engine_broken:
            return None
        try:
            import pyttsx3  # type: ignore

            eng = pyttsx3.init()
            # quick sanity probe
            _ = eng.getProperty("rate")
            _engine = eng
            return _engine
        except Exception as e:
            print(f"[tts] pyttsx3 unavailable ({e}); falling back to `say`.", file=sys.stderr)
            _engine_broken = True
            return None


def _speak_pyttsx3(text: str, blocking: bool) -> bool:
    """Returns True on success, False if engine failed."""
    eng = _try_init_pyttsx3()
    if eng is None:
        return False
    try:
        with _engine_lock:
            eng.say(text)
            if blocking:
                eng.runAndWait()
            else:
                # non-blocking via thread
                t = threading.Thread(target=eng.runAndWait, daemon=True)
                t.start()
        return True
    except Exception as e:
        print(f"[tts] pyttsx3 speak error ({e}); falling back to `say`.", file=sys.stderr)
        global _engine_broken
        _engine_broken = True
        return False


def _speak_say(text: str, blocking: bool) -> bool:
    """macOS `say` fallback."""
    if platform.system() != "Darwin":
        return False
    try:
        if blocking:
            subprocess.run(["say", text], check=False)
        else:
            subprocess.Popen(["say", text])
        return True
    except FileNotFoundError:
        return False
    except Exception as e:
        print(f"[tts] `say` error: {e}", file=sys.stderr)
        return False


def speak(text: str, blocking: bool = True) -> None:
    """Speak text. Tries pyttsx3 first, falls back to macOS `say`."""
    if not text:
        return
    print(f"🔊 Nova: {text}", flush=True)

    # Try pyttsx3 with a hard timeout to avoid macOS hangs.
    if not _engine_broken:
        done = threading.Event()
        ok = {"v": False}

        def runner():
            ok["v"] = _speak_pyttsx3(text, blocking=True)
            done.set()

        t = threading.Thread(target=runner, daemon=True)
        t.start()
        # 15s is plenty for a normal sentence; if pyttsx3 hangs, fall through.
        finished = done.wait(timeout=15.0)
        if finished and ok["v"]:
            return
        if not finished:
            print("[tts] pyttsx3 timed out; falling back to `say`.", file=sys.stderr)
            globals()["_engine_broken"] = True

    # Fallback: macOS say
    if _speak_say(text, blocking=blocking):
        return

    # Last resort: just printed it above.
    print("[tts] No working TTS backend; printed instead.", file=sys.stderr)

# tweak
