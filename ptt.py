"""Push-to-talk for Nova.

Hold SPACEBAR to record. Release to transcribe + execute + speak.
Press ESC to quit.

Usage::

    python ptt.py
"""

from __future__ import annotations

import queue
import sys
import threading
import time
from pathlib import Path
from typing import List, Optional

import numpy as np

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from memory import get_default_memory  # noqa: E402

# Soft imports so this script still starts even if pieces are missing.
try:
    import sounddevice as sd  # type: ignore
except Exception as e:
    print(f"❌ sounddevice unavailable: {e}")
    print("   brew install portaudio && pip install sounddevice")
    sys.exit(1)

try:
    from engine.stt import WhisperSTT  # type: ignore
except Exception as e:
    print(f"⚠️  engine.stt unavailable ({e}); using stub.")

    class WhisperSTT:  # type: ignore
        def __init__(self, *a, **kw): ...
        def transcribe(self, audio, sample_rate: int = 16000) -> str:
            return ""

try:
    from engine.tts import speak  # type: ignore
except Exception as e:
    print(f"⚠️  engine.tts unavailable ({e}); using print fallback.")

    def speak(text: str, blocking: bool = True) -> None:  # type: ignore
        print(f"🔊 Nova: {text}")

try:
    from actions import handle_command  # type: ignore
except Exception as e:
    print(f"⚠️  actions.handle_command unavailable ({e}); using echo stub.")

    def handle_command(text: str) -> str:  # type: ignore
        return f"(stub) I heard: {text}"

try:
    from pynput import keyboard  # type: ignore
except Exception as e:
    print(f"❌ pynput unavailable: {e}")
    print("   pip install pynput")
    sys.exit(1)


SAMPLE_RATE = 16000
CHUNK_SAMPLES = int(SAMPLE_RATE * 0.1)  # 100 ms

# State machine
STATE_IDLE = "IDLE"
STATE_RECORDING = "RECORDING"
STATE_PROCESSING = "PROCESSING"


class PTT:
    def __init__(self) -> None:
        self.memory = get_default_memory()
        self.stt = WhisperSTT()
        self.state = STATE_IDLE
        self._lock = threading.Lock()
        self._buf: List[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._space_down = False
        self._stop = threading.Event()

    # ---------- audio ---------- #

    def _audio_cb(self, indata, frames, time_info, status):
        if status:
            print(f"⚠️  audio status: {status}", file=sys.stderr)
        if self.state != STATE_RECORDING:
            return
        mono = indata[:, 0] if indata.ndim > 1 else indata
        self._buf.append(np.asarray(mono, dtype=np.float32).copy())

    def _start_stream(self) -> None:
        if self._stream is not None:
            return
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=CHUNK_SAMPLES,
            callback=self._audio_cb,
        )
        self._stream.start()

    def _stop_stream(self) -> None:
        if self._stream is None:
            return
        try:
            self._stream.stop()
            self._stream.close()
        except Exception:
            pass
        self._stream = None

    # ---------- state transitions ---------- #

    def _set_state(self, new: str) -> None:
        old = self.state
        self.state = new
        print(f"   [{old} → {new}]", flush=True)

    def _start_recording(self) -> None:
        with self._lock:
            if self.state != STATE_IDLE:
                return
            self._buf = []
            self._set_state(STATE_RECORDING)
        print("🎤 Recording... (release SPACE to stop)", flush=True)

    def _stop_recording_and_process(self) -> None:
        with self._lock:
            if self.state != STATE_RECORDING:
                return
            self._set_state(STATE_PROCESSING)
            chunks = self._buf
            self._buf = []

        if not chunks:
            print("   (nothing recorded)")
            self._set_state(STATE_IDLE)
            return

        audio = np.concatenate(chunks).astype(np.float32, copy=False)
        duration = audio.size / float(SAMPLE_RATE)
        print(f"🧠 Transcribing {duration:.1f}s of audio...", flush=True)

        try:
            text = self.stt.transcribe(audio, sample_rate=SAMPLE_RATE) or ""
        except Exception as e:
            print(f"❌ STT error: {e}")
            text = ""

        text = text.strip()
        if not text:
            print("   (no speech detected)")
            self._set_state(STATE_IDLE)
            return

        print(f"📝 You: {text}")

        try:
            response = handle_command(text)
        except Exception as e:
            response = f"Error: {e}"

        response = str(response or "")
        self.memory.add_history(text, response)

        if response:
            try:
                speak(response, blocking=True)
            except Exception as e:
                print(f"⚠️  speak failed: {e}")

        self._set_state(STATE_IDLE)
        print("\n[Hold SPACE to talk · ESC to quit]\n", flush=True)

    # ---------- keyboard ---------- #

    def _on_press(self, key) -> None:
        if key == keyboard.Key.esc:
            print("👋 Exiting.")
            self._stop.set()
            return False  # stop listener
        if key == keyboard.Key.space:
            if self._space_down:
                return
            self._space_down = True
            if self.state == STATE_IDLE:
                self._start_recording()

    def _on_release(self, key) -> None:
        if key == keyboard.Key.space:
            if not self._space_down:
                return
            self._space_down = False
            if self.state == STATE_RECORDING:
                # Run processing in a worker so the listener stays responsive.
                threading.Thread(
                    target=self._stop_recording_and_process,
                    daemon=True,
                ).start()

    # ---------- run ---------- #

    def run(self) -> None:
        print("=" * 60)
        print("🤖 Nova — Push-to-talk")
        print("=" * 60)
        print("[Hold SPACE to talk · ESC to quit]")
        print()

        self._start_stream()

        try:
            with keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release,
                suppress=False,
            ) as listener:
                while not self._stop.is_set() and listener.running:
                    time.sleep(0.05)
        finally:
            self._stop_stream()


def main() -> None:
    try:
        PTT().run()
    except KeyboardInterrupt:
        print("\n👋 Interrupted.")


if __name__ == "__main__":
    main()

# tweak
