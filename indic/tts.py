"""
Indic-Parler-TTS wrapper.

Model:  ai4bharat/indic-parler-tts  (~2 GB)
Output: 24 kHz mono float32 audio.

The voice description is a natural-language prompt that the model uses
to condition timbre/pace/emotion. We auto-build a sensible default per
language, but callers can override.

Example
-------
    from indic.tts import IndicTTS
    tts = IndicTTS()
    audio = tts.synthesize("नमस्ते, आप कैसे हैं?", language="hi")
    tts.speak("வணக்கம்", language="ta")
"""

from typing import Optional
import numpy as np

from .languages import LANGUAGES, get_language


_MODEL_NAME = "ai4bharat/indic-parler-tts"
_DEFAULT_SAMPLE_RATE = 24000


class IndicTTS:
    """Lazy-loaded Indic-Parler-TTS wrapper."""

    def __init__(self):
        self._model = None
        self._tokenizer = None
        self._desc_tokenizer = None
        self._device = "cpu"
        self._dtype = None
        self.sample_rate = _DEFAULT_SAMPLE_RATE
        self._load_error: Optional[str] = None

    # ------------------------------------------------------------------
    def _load(self) -> bool:
        if self._model is not None:
            return True
        if self._load_error is not None:
            return False

        try:
            import torch
            from transformers import AutoTokenizer
        except Exception as e:  # pragma: no cover
            self._load_error = f"transformers/torch not installed: {e}"
            return False

        try:
            from parler_tts import ParlerTTSForConditionalGeneration  # type: ignore
        except Exception as e:
            self._load_error = (
                f"parler_tts not installed: {e}. "
                "Run: pip install git+https://github.com/huggingface/parler-tts.git"
            )
            return False

        try:
            dtype = torch.float16 if torch.cuda.is_available() else torch.float32
            self._dtype = dtype
            self._model = ParlerTTSForConditionalGeneration.from_pretrained(
                _MODEL_NAME, torch_dtype=dtype
            )
            self._tokenizer = AutoTokenizer.from_pretrained(_MODEL_NAME)
            desc_name = self._model.config.text_encoder._name_or_path
            self._desc_tokenizer = AutoTokenizer.from_pretrained(desc_name)
            if torch.cuda.is_available():
                self._device = "cuda"
                self._model = self._model.to("cuda")
            self._model.eval()

            # Try to read true sample rate from model config
            try:
                sr = getattr(self._model.config, "sampling_rate", None) \
                    or getattr(self._model.audio_encoder.config, "sampling_rate", None)
                if sr:
                    self.sample_rate = int(sr)
            except Exception:
                pass
            return True
        except Exception as e:
            self._load_error = (
                f"Failed to load {_MODEL_NAME}: {e}. "
                "First run downloads ~2GB."
            )
            return False

    # ------------------------------------------------------------------
    def _default_description(self, language: str) -> str:
        info = get_language(language) or LANGUAGES["hi"]
        lang_name = info["name"]
        return (
            f"A clear, expressive female voice speaking {lang_name} "
            "with a neutral tone, natural pacing, and high recording quality."
        )

    # ------------------------------------------------------------------
    def synthesize(
        self,
        text: str,
        language: str = "hi",
        voice_description: Optional[str] = None,
    ) -> np.ndarray:
        """Synthesize speech and return the audio waveform.

        Returns numpy float32 mono. Sample rate is in `self.sample_rate`.
        On failure returns an empty array (and logs an error).
        """
        if not text or not text.strip():
            return np.zeros(0, dtype=np.float32)
        if not self._load():
            print(f"[indic.tts] {self._load_error}")
            return np.zeros(0, dtype=np.float32)

        try:
            import torch
        except Exception as e:  # pragma: no cover
            print(f"[indic.tts] torch missing: {e}")
            return np.zeros(0, dtype=np.float32)

        description = voice_description or self._default_description(language)

        try:
            desc_inputs = self._desc_tokenizer(
                description, return_tensors="pt"
            ).to(self._device)
            prompt_inputs = self._tokenizer(
                text, return_tensors="pt"
            ).to(self._device)

            with torch.no_grad():
                generation = self._model.generate(
                    input_ids=desc_inputs.input_ids,
                    attention_mask=desc_inputs.attention_mask,
                    prompt_input_ids=prompt_inputs.input_ids,
                    prompt_attention_mask=prompt_inputs.attention_mask,
                )
            audio = generation.cpu().to(torch.float32).numpy().squeeze()
            if audio.ndim > 1:
                audio = audio.mean(axis=0)
            return audio.astype(np.float32)
        except Exception as e:
            print(f"[indic.tts] synthesis failed: {e}")
            return np.zeros(0, dtype=np.float32)

    # ------------------------------------------------------------------
    def speak(
        self,
        text: str,
        language: str = "hi",
        voice_description: Optional[str] = None,
    ) -> None:
        """Synthesize and play through the default audio device."""
        audio = self.synthesize(text, language, voice_description)
        if audio.size == 0:
            return
        try:
            import sounddevice as sd
            sd.play(audio, samplerate=self.sample_rate)
            sd.wait()
        except Exception as e:
            print(f"[indic.tts] playback failed (sounddevice): {e}")

    # ------------------------------------------------------------------
    def save_wav(
        self,
        text: str,
        path: str,
        language: str = "hi",
        voice_description: Optional[str] = None,
    ) -> bool:
        """Synthesize and write a WAV file. Returns True on success."""
        audio = self.synthesize(text, language, voice_description)
        if audio.size == 0:
            return False
        try:
            import soundfile as sf
            sf.write(path, audio, self.sample_rate)
            return True
        except Exception as e:
            print(f"[indic.tts] save_wav failed: {e}")
            return False


# Module-level singleton
_default: Optional[IndicTTS] = None


def synthesize(text: str, language: str = "hi") -> np.ndarray:
    global _default
    if _default is None:
        _default = IndicTTS()
    return _default.synthesize(text, language=language)


def speak(text: str, language: str = "hi") -> None:
    global _default
    if _default is None:
        _default = IndicTTS()
    _default.speak(text, language=language)

# tweak
