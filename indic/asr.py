"""
AI4Bharat ASR wrapper.

Primary backend:  ai4bharat/indic-conformer-600m-multilingual
Fallback backend: openai-whisper / faster-whisper multilingual

Both backends are optional. The class first tries the IndicConformer; if
that fails (network, missing custom code, etc.) it transparently switches
to the Whisper fallback.

Audio convention
----------------
- numpy float32 array, mono
- 16 kHz sample rate (resample upstream if your source differs)
"""

from typing import Optional
import numpy as np

from .languages import get_language


_CONFORMER_MODEL = "ai4bharat/indic-conformer-600m-multilingual"
_WHISPER_FALLBACK_SIZE = "small"  # ~470MB; users can swap to 'medium' for accuracy


class IndicASR:
    """Lazy ASR wrapper. Picks IndicConformer; falls back to Whisper."""

    def __init__(self, prefer: str = "conformer"):
        if prefer not in ("conformer", "whisper"):
            raise ValueError("prefer must be 'conformer' or 'whisper'")
        self.prefer = prefer
        self._backend: Optional[str] = None  # 'conformer' | 'whisper'
        self._model = None
        self._processor = None
        self._device = "cpu"
        self._load_error: Optional[str] = None

    # ------------------------------------------------------------------
    def _load(self) -> bool:
        if self._model is not None:
            return True
        if self._load_error is not None:
            return False

        try:
            import torch  # noqa: F401
        except Exception as e:  # pragma: no cover
            self._load_error = f"torch not installed: {e}"
            return False

        if self.prefer == "conformer":
            if self._load_conformer():
                return True
            # Try whisper fallback
            if self._load_whisper():
                return True
        else:
            if self._load_whisper():
                return True
            if self._load_conformer():
                return True

        if self._load_error is None:
            self._load_error = "no ASR backend available"
        return False

    def _load_conformer(self) -> bool:
        try:
            import torch
            from transformers import AutoModel, AutoFeatureExtractor

            self._processor = AutoFeatureExtractor.from_pretrained(
                _CONFORMER_MODEL, trust_remote_code=True
            )
            self._model = AutoModel.from_pretrained(
                _CONFORMER_MODEL, trust_remote_code=True
            )
            if torch.cuda.is_available():
                self._device = "cuda"
                self._model = self._model.to("cuda")
            self._backend = "conformer"
            return True
        except Exception as e:
            self._load_error = f"conformer load failed: {e}"
            self._model = None
            self._processor = None
            return False

    def _load_whisper(self) -> bool:
        # Try faster-whisper first (fast, CPU-friendly), then openai-whisper.
        try:
            from faster_whisper import WhisperModel  # type: ignore
            self._model = WhisperModel(
                _WHISPER_FALLBACK_SIZE, device="auto", compute_type="int8"
            )
            self._backend = "faster-whisper"
            self._load_error = None
            return True
        except Exception:
            pass

        try:
            import whisper  # type: ignore
            self._model = whisper.load_model(_WHISPER_FALLBACK_SIZE)
            self._backend = "whisper"
            self._load_error = None
            return True
        except Exception as e:
            self._load_error = f"whisper fallback failed: {e}"
            return False

    # ------------------------------------------------------------------
    def transcribe(
        self,
        audio: np.ndarray,
        language: str = "hi",
        sample_rate: int = 16000,
    ) -> str:
        """Transcribe an audio buffer.

        Args:
            audio: numpy float32 array, mono.
            language: short ISO code ('hi', 'ta', 'en', ...).
            sample_rate: input sample rate in Hz.
        """
        if audio is None or len(audio) == 0:
            return ""
        if not self._load():
            return f"[ASR unavailable: {self._load_error}]"

        info = get_language(language)
        if info is None:
            return f"[unknown language: {language}]"
        lang_code = info["code"]

        # Normalize to float32 mono
        a = np.asarray(audio)
        if a.dtype != np.float32:
            a = a.astype(np.float32)
        if a.ndim > 1:
            a = a.mean(axis=1)

        try:
            if self._backend == "conformer":
                return self._transcribe_conformer(a, lang_code, sample_rate)
            if self._backend == "faster-whisper":
                return self._transcribe_faster_whisper(a, lang_code, sample_rate)
            if self._backend == "whisper":
                return self._transcribe_whisper(a, lang_code, sample_rate)
            return f"[no ASR backend loaded]"
        except Exception as e:
            return f"[transcription failed: {e}]"

    # ------------------------------------------------------------------
    def _transcribe_conformer(self, audio: np.ndarray, lang: str, sr: int) -> str:
        import torch

        # Some IndicConformer revisions expose a `.transcribe()` helper that
        # takes a tensor directly. Try that first; otherwise use generate().
        wav = torch.from_numpy(audio).float()
        if wav.ndim == 1:
            wav = wav.unsqueeze(0)
        if self._device == "cuda":
            wav = wav.to("cuda")

        if hasattr(self._model, "transcribe"):
            try:
                # Most common signature: model.transcribe(wav, lang, decoding)
                return self._model.transcribe(wav, lang, "rnnt").strip()
            except TypeError:
                try:
                    return self._model.transcribe(wav, lang).strip()
                except Exception:
                    pass

        # Fallback path: feature extractor + generate
        feats = self._processor(
            audio, sampling_rate=sr, return_tensors="pt"
        )
        feats = {k: v.to(self._device) for k, v in feats.items()}
        with torch.no_grad():
            out = self._model.generate(**feats)
        # AutoModel may not have batch_decode; try processor first.
        try:
            text = self._processor.batch_decode(out, skip_special_tokens=True)[0]
        except Exception:
            text = str(out)
        return text.strip()

    def _transcribe_faster_whisper(
        self, audio: np.ndarray, lang: str, sr: int
    ) -> str:
        # faster-whisper accepts 16kHz float32 numpy directly
        if sr != 16000:
            audio = _resample(audio, sr, 16000)
        segments, _ = self._model.transcribe(
            audio, language=None if lang == "auto" else lang, beam_size=5
        )
        return "".join(seg.text for seg in segments).strip()

    def _transcribe_whisper(self, audio: np.ndarray, lang: str, sr: int) -> str:
        if sr != 16000:
            audio = _resample(audio, sr, 16000)
        result = self._model.transcribe(audio, language=lang)
        return (result.get("text") or "").strip()


# ----------------------------------------------------------------------
def _resample(audio: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out:
        return audio
    try:
        import librosa
        return librosa.resample(audio, orig_sr=sr_in, target_sr=sr_out)
    except Exception:
        # naive linear resample
        ratio = sr_out / float(sr_in)
        n_out = int(round(len(audio) * ratio))
        if n_out <= 0:
            return audio
        idx = np.linspace(0, len(audio) - 1, n_out).astype(np.int64)
        return audio[idx]


# Module-level singleton
_default: Optional[IndicASR] = None


def transcribe(
    audio: np.ndarray, language: str = "hi", sample_rate: int = 16000
) -> str:
    """Convenience wrapper using a shared IndicASR instance."""
    global _default
    if _default is None:
        _default = IndicASR()
    return _default.transcribe(audio, language=language, sample_rate=sample_rate)

# tweak
