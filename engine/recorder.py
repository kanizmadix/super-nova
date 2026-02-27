"""Continuous microphone capture with energy-based VAD chunking."""

from __future__ import annotations

import queue
import sys
import time

import numpy as np

try:
    import sounddevice as sd
except Exception as e:  # pragma: no cover
    sd = None
    _SD_IMPORT_ERROR = e
else:
    _SD_IMPORT_ERROR = None

from engine.vad import EnergyVAD, rms


class ContinuousRecorder:
    """Continuous mic capture using sounddevice.InputStream + VAD chunking."""

    def __init__(self, sample_rate: int = 16000, chunk_duration: float = 0.5):
        if sd is None:
            raise RuntimeError(
                f"sounddevice could not be imported: {_SD_IMPORT_ERROR}. "
                "Install portaudio (`brew install portaudio`) and `pip install sounddevice`."
            )
        self.sample_rate = int(sample_rate)
        self.chunk_duration = float(chunk_duration)
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.vad = EnergyVAD()
        self._q: queue.Queue[np.ndarray] = queue.Queue()
        self._stream: sd.InputStream | None = None
        self._calibrated = False

    # ------------------------------------------------------------------ #
    # Stream lifecycle
    # ------------------------------------------------------------------ #
    def _callback(self, indata, frames, time_info, status):  # noqa: ARG002
        if status:
            # Non-fatal — print to stderr
            print(f"[recorder] {status}", file=sys.stderr)
        # indata shape: (frames, channels). We use mono.
        mono = indata[:, 0].copy() if indata.ndim > 1 else indata.copy()
        self._q.put(mono.astype(np.float32))

    def _ensure_stream(self) -> None:
        if self._stream is not None:
            return
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self.chunk_size,
            callback=self._callback,
        )
        self._stream.start()

    def close(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def __enter__(self):
        self._ensure_stream()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    # ------------------------------------------------------------------ #
    # Calibration
    # ------------------------------------------------------------------ #
    def calibrate(self, duration: float = 1.0) -> None:
        """Listen for `duration` seconds, set noise floor."""
        print("🎤 Calibrating microphone...", flush=True)
        self._ensure_stream()
        # Drain stale audio
        while not self._q.empty():
            try:
                self._q.get_nowait()
            except queue.Empty:
                break
        chunks: list[np.ndarray] = []
        end = time.time() + duration
        while time.time() < end:
            try:
                chunk = self._q.get(timeout=duration)
                chunks.append(chunk)
            except queue.Empty:
                break
        floor = self.vad.calibrate(chunks)
        self._calibrated = True
        print(
            f"   noise floor={floor:.5f}  threshold={self.vad.threshold:.5f}",
            flush=True,
        )

    # ------------------------------------------------------------------ #
    # Main API
    # ------------------------------------------------------------------ #
    def listen_for_speech(
        self,
        max_duration: float = 15.0,
        silence_timeout: float = 1.5,
    ) -> np.ndarray:
        """Block until speech detected, record until `silence_timeout`s of
        trailing silence (or `max_duration` reached). Returns mono float32 audio.
        """
        self._ensure_stream()
        if not self._calibrated:
            self.calibrate(1.0)

        print("🟢 Listening", flush=True)

        # Phase 1: wait for speech
        start_wait = time.time()
        speech_chunk: np.ndarray | None = None
        while True:
            try:
                chunk = self._q.get(timeout=0.5)
            except queue.Empty:
                continue
            if self.vad.is_speech(chunk):
                speech_chunk = chunk
                break
            # Optional: re-calibrate noise floor slowly during long silence
            if time.time() - start_wait > 30.0:
                # Refresh noise floor to adapt to environment
                self.vad.noise_floor = max(self.vad.noise_floor, rms(chunk))
                start_wait = time.time()

        print("🔴 Recording", flush=True)
        recorded: list[np.ndarray] = [speech_chunk]
        last_voice_t = time.time()
        record_start = time.time()

        while True:
            # Cap total duration
            if time.time() - record_start > max_duration:
                break
            try:
                chunk = self._q.get(timeout=0.5)
            except queue.Empty:
                # No new audio; check silence timeout
                if time.time() - last_voice_t > silence_timeout:
                    break
                continue
            recorded.append(chunk)
            if self.vad.is_speech(chunk):
                last_voice_t = time.time()
            elif time.time() - last_voice_t > silence_timeout:
                break

        print("⏸  Silence detected", flush=True)
        if not recorded:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(recorded).astype(np.float32)


def list_input_devices() -> list[dict]:
    """Return list of input-capable devices."""
    if sd is None:
        return []
    devs = sd.query_devices()
    return [d for d in devs if d.get("max_input_channels", 0) > 0]

# tweak
