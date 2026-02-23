# indic — multilingual support for super-nova

Adds 22-language (plus English) coverage to super-nova using the
[AI4Bharat](https://ai4bharat.iitm.ac.in/) model family.

| Module             | What it does                                  | Backend model                                            |
| ------------------ | --------------------------------------------- | -------------------------------------------------------- |
| `languages.py`     | Language registry + ISO/IT2 mappings          | (none — pure Python)                                     |
| `lang_detect.py`   | Detect language/script from text              | (none — Unicode block frequency)                         |
| `translator.py`    | Text translation                              | `ai4bharat/indictrans2-{en-indic,indic-en}-dist-200M`    |
| `asr.py`           | Speech to text                                | `ai4bharat/indic-conformer-600m-multilingual` (+ Whisper fallback) |
| `tts.py`           | Text to speech                                | `ai4bharat/indic-parler-tts`                             |
| `transliterator.py`| Roman ↔ Indic script transliteration          | `ai4bharat-transliteration` (IndicXlit)                  |
| `test_indic.py`    | CLI smoke tester                              | —                                                        |

All modules use **lazy loading** — `import indic` does not download or
load any model. Models are fetched on first use.

## Install

```bash
cd super-nova
pip install -r indic_requirements.txt
```

Some dependencies are not on PyPI and may need a Git install:

```bash
pip install git+https://github.com/huggingface/parler-tts.git
pip install git+https://github.com/VarunGumma/IndicTransToolkit
```

## Model sizes & memory

| Model                                      | Disk    | RAM (CPU) | First-run download |
| ------------------------------------------ | ------- | --------- | ------------------ |
| indictrans2-en-indic-dist-200M             | ~ 800 MB| ~ 1.5 GB  | yes                |
| indictrans2-indic-en-dist-200M             | ~ 800 MB| ~ 1.5 GB  | yes                |
| indic-conformer-600m-multilingual          | ~ 2.3 GB| ~ 3 GB    | yes                |
| indic-parler-tts                           | ~ 2.0 GB| ~ 3 GB    | yes                |
| ai4bharat-transliteration (all langs)      | ~ 200 MB| ~ 0.5 GB  | yes                |
| faster-whisper `small` (ASR fallback)      | ~ 470 MB| ~ 1 GB    | only if used       |

Plan for **4–8 GB RAM free** if you load translator + TTS together,
or **8–12 GB** for translator + ASR + TTS at once.

GPU is auto-detected via `torch.cuda.is_available()`. On GPU we use
`float16`. On CPU we use `float32`. To enable 4-bit quantization on CUDA,
install `bitsandbytes` and load models with `load_in_4bit=True` (not
default; tweak in source if needed).

## Quick usage

```python
from indic.translator import translate
from indic.lang_detect import detect_language
from indic.transliterator import IndicTransliterator
from indic.tts import IndicTTS
from indic.asr import IndicASR

# 1. Translate
print(translate("How are you?", src="en", tgt="hi"))
# नमस्ते — आप कैसे हैं? (or similar)

# 2. Detect
print(detect_language("வணக்கம்"))   # 'ta'

# 3. Transliterate
xlit = IndicTransliterator(languages=["hi"])
print(xlit.to_indic("namaste", language="hi"))   # नमस्ते

# 4. TTS
tts = IndicTTS()
tts.speak("नमस्ते, आप कैसे हैं?", language="hi")

# 5. ASR  (audio = float32 numpy mono @ 16 kHz)
asr = IndicASR()
print(asr.transcribe(audio, language="hi", sample_rate=16000))
```

## Testing

```bash
# Run all smoke tests (some will SKIP if models aren't downloaded yet):
python -m indic.test_indic

# Test a single module:
python -m indic.test_indic --module detect
python -m indic.test_indic --module translate
python -m indic.test_indic --module xlit
python -m indic.test_indic --module tts
python -m indic.test_indic --module asr
```

Tests that need a model that hasn't been downloaded are reported as
SKIP, not FAIL.

## Troubleshooting

- **First run is very slow.** That's the model download (1–3 GB per
  module). Subsequent runs use the HuggingFace cache at
  `~/.cache/huggingface/hub`.
- **`IndicTransToolkit` install fails.** The translator falls back to
  manual language-tag prepending using only `transformers`. Quality is
  comparable.
- **`parler-tts` install fails.** Install from source:
  `pip install git+https://github.com/huggingface/parler-tts.git`.
- **`ai4bharat-transliteration` import errors on Apple Silicon.** Make
  sure you have `torch` built for arm64 (`pip install torch` from
  PyPI's standard wheel).
- **Out of memory on CPU.** Don't keep all four backends loaded at the
  same time. Drop a translator/tts instance and let Python GC reclaim
  RAM, or run in subprocesses.
- **ASR conformer fails to load.** The `IndicASR` class will fall back
  to `faster-whisper`. Install via `pip install faster-whisper`.

## Links

- AI4Bharat: <https://ai4bharat.iitm.ac.in/>
- IndicTrans2: <https://github.com/AI4Bharat/IndicTrans2>
- Indic-Parler-TTS: <https://huggingface.co/ai4bharat/indic-parler-tts>
- IndicConformer: <https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual>
- IndicXlit: <https://github.com/AI4Bharat/IndicXlit>
