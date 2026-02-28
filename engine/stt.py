"""Whisper STT via faster-whisper."""

from __future__ import annotations

import threading

import numpy as np


class WhisperSTT:
    """Lazy-loaded faster-whisper wrapper. CPU/int8 by default."""

    def __init__(self, model_size: str = "base.en"):
        self.model_size = model_size
        self._model = None
        self._lock = threading.Lock()

    def _ensure_model(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            print(
                f"📥 Loading Whisper {self.model_size} (first time only, ~140MB)...",
                flush=True,
            )
            try:
                from faster_whisper import WhisperModel
            except ImportError as e:
                raise RuntimeError(
                    "faster-whisper not installed. Run `pip install faster-whisper`."
                ) from e
            self._model = WhisperModel(
                model_size_or_path=self.model_size,
                device="cpu",
                compute_type="int8",
            )
            print("   Whisper ready.", flush=True)

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        """Return transcribed text — lowercased and stripped."""
        if audio is None or len(audio) == 0:
            return ""
        # Need at least ~0.1s of audio
        if len(audio) < int(0.1 * sample_rate):
            return ""
        # Whisper expects float32 mono in [-1, 1]
        a = audio.astype(np.float32)
        peak = float(np.max(np.abs(a))) if a.size else 0.0
        if peak < 1e-4:
            return ""
        # If somehow over 1, normalize
        if peak > 1.0:
            a = a / peak

        # Resample to 16k if needed
        if sample_rate != 16000:
            try:
                from scipy.signal import resample_poly  # type: ignore

                a = resample_poly(a, 16000, sample_rate).astype(np.float32)
            except Exception:
                # Naive fallback: linear interpolation
                ratio = 16000 / sample_rate
                idx = np.arange(0, len(a) * ratio) / ratio
                idx = idx[idx < len(a) - 1].astype(np.int64)
                a = a[idx]

        self._ensure_model()
        try:
            segments, _info = self._model.transcribe(
                a,
                language="en",
                beam_size=1,
                vad_filter=False,
            )
            text = " ".join(seg.text for seg in segments).strip().lower()
            return text
        except Exception as e:
            print(f"[stt] transcribe error: {e}", flush=True)
            return ""

# tweak
