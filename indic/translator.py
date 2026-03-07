"""
IndicTrans2 wrapper for English <-> 22 Indian-language translation.

Models (distilled, ~800MB each):
    ai4bharat/indictrans2-en-indic-dist-200M
    ai4bharat/indictrans2-indic-en-dist-200M

Usage
-----
    from indic.translator import translate
    translate("How are you?", src="en", tgt="hi")
    translate("नमस्ते, आप कैसे हैं?", src="hi", tgt="en")

The `IndicTranslator` class loads its model lazily on first call and
re-uses it across subsequent calls. Two translator singletons are kept
inside the module: one en->indic, one indic->en.
"""

from typing import Optional, List
import os

from .languages import LANGUAGES, get_language, to_it2
from .lang_detect import detect_language


# Suppress noisy HF logs unless user wants them
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")


_EN_INDIC_MODEL = "ai4bharat/indictrans2-en-indic-dist-200M"
_INDIC_EN_MODEL = "ai4bharat/indictrans2-indic-en-dist-200M"


class IndicTranslator:
    """Lazy-loaded IndicTrans2 translator for one direction."""

    def __init__(self, direction: str = "en-indic"):
        if direction not in ("en-indic", "indic-en"):
            raise ValueError("direction must be 'en-indic' or 'indic-en'")
        self.direction = direction
        self.model_name = (
            _EN_INDIC_MODEL if direction == "en-indic" else _INDIC_EN_MODEL
        )
        self._model = None
        self._tokenizer = None
        self._processor = None
        self._device = "cpu"
        self._using_processor = False
        self._load_error: Optional[str] = None

    # ------------------------------------------------------------------
    # loading
    # ------------------------------------------------------------------
    def _load(self) -> bool:
        if self._model is not None:
            return True
        if self._load_error is not None:
            # Don't retry on every call; user can call .reset() if they want.
            return False

        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except Exception as e:  # pragma: no cover - import error path
            self._load_error = (
                f"transformers/torch not installed: {e}. "
                "Run: pip install -r indic_requirements.txt"
            )
            return False

        try:
            self._tokenizer = AutoTokenizer.from_pretrained(
                self.model_name, trust_remote_code=True
            )
            dtype = torch.float16 if torch.cuda.is_available() else torch.float32
            self._model = AutoModelForSeq2SeqLM.from_pretrained(
                self.model_name,
                trust_remote_code=True,
                torch_dtype=dtype,
            )
        except Exception as e:
            self._load_error = (
                f"Failed to load {self.model_name}: {e}. "
                "First run downloads ~800MB; check network/disk."
            )
            return False

        # IndicProcessor is recommended but optional. Fall back to manual
        # language-tag prepending if it isn't installed.
        try:
            from IndicTransToolkit.processor import IndicProcessor  # type: ignore
            self._processor = IndicProcessor(inference=True)
            self._using_processor = True
        except Exception:
            self._processor = None
            self._using_processor = False

        if torch.cuda.is_available():
            self._device = "cuda"
            self._model = self._model.to("cuda")
        self._model.eval()
        return True

    def reset(self) -> None:
        """Drop the cached model so the next call re-attempts loading."""
        self._model = None
        self._tokenizer = None
        self._processor = None
        self._using_processor = False
        self._load_error = None

    # ------------------------------------------------------------------
    # translation
    # ------------------------------------------------------------------
    def translate(self, text: str, src_lang: str, tgt_lang: str) -> str:
        """Translate `text` from `src_lang` to `tgt_lang`.

        `src_lang` / `tgt_lang` are IndicTrans2 tags like 'eng_Latn',
        'hin_Deva', 'tam_Taml'.
        """
        if not text or not text.strip():
            return ""
        if not self._load():
            return f"[translator unavailable: {self._load_error}]"

        try:
            import torch
        except Exception as e:  # pragma: no cover
            return f"[torch missing: {e}]"

        sentences: List[str] = [text]

        try:
            if self._using_processor and self._processor is not None:
                batch = self._processor.preprocess_batch(
                    sentences, src_lang=src_lang, tgt_lang=tgt_lang
                )
                inputs = self._tokenizer(
                    batch,
                    truncation=True,
                    padding="longest",
                    return_tensors="pt",
                    return_attention_mask=True,
                ).to(self._device)
            else:
                # Manual fallback: prepend "<src> <tgt>" tags as IndicTrans2 expects.
                tagged = [f"{src_lang} {tgt_lang} {s}" for s in sentences]
                inputs = self._tokenizer(
                    tagged,
                    truncation=True,
                    padding="longest",
                    return_tensors="pt",
                    return_attention_mask=True,
                ).to(self._device)

            with torch.no_grad():
                out = self._model.generate(
                    **inputs,
                    use_cache=True,
                    max_length=256,
                    num_beams=5,
                    num_return_sequences=1,
                )

            decoded = self._tokenizer.batch_decode(
                out, skip_special_tokens=True, clean_up_tokenization_spaces=True
            )
            if self._using_processor and self._processor is not None:
                decoded = self._processor.postprocess_batch(decoded, lang=tgt_lang)
            return decoded[0] if decoded else ""
        except Exception as e:
            return f"[translation failed: {e}]"


# ----------------------------------------------------------------------
# Module-level singletons + convenience function
# ----------------------------------------------------------------------
_en_indic: Optional[IndicTranslator] = None
_indic_en: Optional[IndicTranslator] = None


def _get(direction: str) -> IndicTranslator:
    global _en_indic, _indic_en
    if direction == "en-indic":
        if _en_indic is None:
            _en_indic = IndicTranslator("en-indic")
        return _en_indic
    if _indic_en is None:
        _indic_en = IndicTranslator("indic-en")
    return _indic_en


def translate(text: str, src: str = "auto", tgt: str = "en") -> str:
    """High-level translation.

    Args:
        text: input string.
        src: short code ('hi', 'ta', ...) or 'auto' to detect.
        tgt: short code; defaults to 'en'.
    """
    if not text or not text.strip():
        return ""

    if src == "auto":
        src = detect_language(text)

    src_info = get_language(src)
    tgt_info = get_language(tgt)
    if src_info is None:
        return f"[unknown source language: {src}]"
    if tgt_info is None:
        return f"[unknown target language: {tgt}]"
    if src_info["code"] == tgt_info["code"]:
        return text

    src_tag = src_info["it2"]
    tgt_tag = tgt_info["it2"]

    # Pick direction. IndicTrans2 has separate models for en->indic and indic->en.
    # Indic<->Indic isn't directly supported by these distilled models; we
    # bridge through English when needed.
    if src_info["code"] == "en":
        return _get("en-indic").translate(text, src_tag, tgt_tag)
    if tgt_info["code"] == "en":
        return _get("indic-en").translate(text, src_tag, tgt_tag)

    # indic -> indic via English bridge
    eng_tag = LANGUAGES["en"]["it2"]
    intermediate = _get("indic-en").translate(text, src_tag, eng_tag)
    if intermediate.startswith("[") and intermediate.endswith("]"):
        return intermediate
    return _get("en-indic").translate(intermediate, eng_tag, tgt_tag)


def translate_batch(texts: List[str], src: str = "auto", tgt: str = "en") -> List[str]:
    """Translate a list of strings. Currently calls `translate` per item;
    keeping the API for future batched-inference optimization."""
    return [translate(t, src, tgt) for t in texts]

# tweak
