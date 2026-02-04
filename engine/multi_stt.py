"""
Smart STT router.

Detects the desired language and dispatches to the appropriate backend:
    - English ('en') or no hint -> Whisper (engine.stt.WhisperSTT)
    - Indic codes -> indic.asr.IndicASR (soft import)
    - Fallback when indic.asr is missing -> faster-whisper multilingual model

The router lazy-loads each backend on first use.
"""

from __future__ import annotations

import threading
from typing import Optional, Tuple

import numpy as np


class MultilingualSTT:
    """Routes audio to the best STT backend for the requested language."""

    def __init__(self, default_lang: str = "en") -> None:
        self.default_lang = default_lang
        self._english_stt = None
        self._indic_stt = None
        self._indic_kind: Optional[str] = None  # 'indic' | 'whisper-fallback'
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Backends
    # ------------------------------------------------------------------
    def _ensure_english(self):
        if self._english_stt is not None:
            return self._english_stt
        with self._lock:
            if self._english_stt is None:
                from engine.stt import WhisperSTT  # type: ignore
                self._english_stt = WhisperSTT()
        return self._english_stt

    def _ensure_indic(self):
        """Try IndicASR first; fall back to a multilingual Whisper model."""
        if self._indic_stt is not None:
            return self._indic_stt, self._indic_kind
        with self._lock:
            if self._indic_stt is not None:
                return self._indic_stt, self._indic_kind
            # Preferred: dedicated AI4Bharat IndicASR
            try:
                from indic.asr import IndicASR  # type: ignore
                print("📥 Loading IndicASR (first-time download may take a while)...",
                      flush=True)
                self._indic_stt = IndicASR()
                self._indic_kind = "indic"
                return self._indic_stt, self._indic_kind
            except Exception as e:
                print(
                    f"[multi_stt] IndicASR unavailable ({e}); "
                    "falling back to multilingual Whisper.",
                    flush=True,
                )
            # Fallback: faster-whisper multilingual base
            try:
                from faster_whisper import WhisperModel  # type: ignore
                self._indic_stt = WhisperModel(
                    "base", device="cpu", compute_type="int8"
                )
                self._indic_kind = "whisper-fallback"
            except Exception as e:
                raise RuntimeError(
                    f"No multilingual STT backend available: {e}"
                ) from e
            return self._indic_stt, self._indic_kind

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def transcribe(
        self,
        audio: np.ndarray,
        language_hint: Optional[str] = None,
        sample_rate: int = 16000,
    ) -> Tuple[str, str]:
        """Return (text, detected_language)."""
        if audio is None or len(audio) == 0:
            return "", language_hint or self.default_lang

        lang = (language_hint or self.default_lang or "en").strip().lower()

        # English path -> existing English-only Whisper.
        if lang == "en":
            stt = self._ensure_english()
            text = stt.transcribe(audio, sample_rate=sample_rate)
            return text or "", "en"

        # Indic / multilingual path
        try:
            backend, kind = self._ensure_indic()
        except Exception as e:
            print(f"[multi_stt] indic path failed: {e}; using English Whisper.",
                  flush=True)
            stt = self._ensure_english()
            text = stt.transcribe(audio, sample_rate=sample_rate)
            return text or "", "en"

        if kind == "indic":
            try:
                text = backend.transcribe(audio, language=lang)
            except TypeError:
                # Some IndicASR signatures differ
                text = backend.transcribe(audio)
            detected = lang
            try:
                from indic.lang_detect import detect_language  # type: ignore
                detected = detect_language(text) or lang
            except Exception:
                pass
            return (text or ""), detected

        # whisper-fallback
        a = audio.astype(np.float32)
        if sample_rate != 16000:
            try:
                from scipy.signal import resample_poly  # type: ignore
                a = resample_poly(a, 16000, sample_rate).astype(np.float32)
            except Exception:
                ratio = 16000 / sample_rate
                idx = (np.arange(0, len(a) * ratio) / ratio).astype(np.int64)
                idx = idx[idx < len(a)]
                a = a[idx]
        try:
            segments, info = backend.transcribe(a, language=lang)
            text = " ".join(seg.text for seg in segments).strip()
            detected = getattr(info, "language", lang) or lang
            return text, detected
        except Exception as e:
            print(f"[multi_stt] whisper-fallback failed: {e}", flush=True)
            return "", lang
