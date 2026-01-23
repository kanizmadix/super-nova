#!/usr/bin/env python3
"""Nova quickstart — verify each component works independently."""

from __future__ import annotations

import os
import sys
import time
import traceback

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


def step(idx: int, total: int, label: str) -> None:
    print(f"[{idx}/{total}] {label}", flush=True)


def main() -> int:
    print("🧪 Nova Quickstart Verification\n")
    total = 4
    failures = 0

    # 1) Microphone access
    step(1, total, "Testing microphone access...")
    try:
        import sounddevice as sd  # type: ignore

        devs = sd.query_devices()
        inputs = [d for d in devs if d.get("max_input_channels", 0) > 0]
        if not inputs:
            print("   ❌ No input devices found.")
            failures += 1
        else:
            print(f"   ✅ OK ({len(inputs)} input devices found)")
    except Exception as e:
        print(f"   ❌ FAIL: {e}")
        traceback.print_exc()
        failures += 1

    # 2) TTS
    step(2, total, 'Testing TTS (you should hear "Hello from Nova")...')
    try:
        from engine.tts import speak

        speak("Hello from Nova")
        print("   ✅ OK")
    except Exception as e:
        print(f"   ❌ FAIL: {e}")
        traceback.print_exc()
        failures += 1

    # 3) Whisper STT — record 3 seconds, transcribe
    step(3, total, "Testing Whisper STT (recording 3 sec — say something)...")
    try:
        import numpy as np
        import sounddevice as sd  # type: ignore

        from engine.stt import WhisperSTT

        sr = 16000
        secs = 3
        print("   🎙  Recording 3 seconds... speak now.")
        rec = sd.rec(int(secs * sr), samplerate=sr, channels=1, dtype="float32")
        sd.wait()
        audio = rec.reshape(-1)
        stt = WhisperSTT()
        text = stt.transcribe(audio, sample_rate=sr)
        if text:
            print(f'   ✅ OK ("{text}")')
        else:
            print("   ⚠️  STT returned empty string (silence or unclear). Engine loaded OK.")
    except Exception as e:
        print(f"   ❌ FAIL: {e}")
        traceback.print_exc()
        failures += 1

    # 4) Recorder + VAD
    step(4, total, "Testing audio recorder + VAD (speak within 10s)...")
    try:
        from engine.recorder import ContinuousRecorder

        rec = ContinuousRecorder()
        with rec:
            rec.calibrate(1.0)
            t0 = time.time()
            audio = rec.listen_for_speech(max_duration=10.0, silence_timeout=1.0)
        if audio.size > 0:
            secs = audio.size / 16000.0
            print(f"   ✅ OK (detected speech, {secs:.1f}s captured)")
        else:
            print("   ⚠️  No speech captured.")
            failures += 1
    except Exception as e:
        print(f"   ❌ FAIL: {e}")
        traceback.print_exc()
        failures += 1

    print()
    if failures == 0:
        print("✨ All systems go! Run: python nova.py")
        return 0
    print(f"⚠️  {failures} check(s) failed. See errors above.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
