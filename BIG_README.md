# Nova — Open Source Multilingual Voice OS

> Jarvis-style voice assistant. 22 Indian languages. 100% open source. Runs on your laptop.

Nova is a privacy-first, offline-capable voice assistant for macOS / Linux / Windows.
It listens for the wake word **"Hey Nova"**, transcribes your speech, dispatches
40+ commands (open apps, search, control music, calculator, weather, jokes, file
operations…), and now speaks **22 Indian languages** through the [AI4Bharat](https://ai4bharat.iitm.ac.in/) model family.

---

## Features

### Voice Control (English)
- Wake word: **"Hey Nova"**, "Hi Nova", "OK Nova"
- Push-to-talk mode (hold `SPACE` in the dashboard)
- 40+ commands across 7 skill modules
- Streaming WebSocket pipeline for low-latency turn-taking

### Multilingual (NEW)
- **Translate** any text between English and 22 Indian languages
- **Transliterate** between Roman and Indic scripts
- **Detect** language automatically from a Unicode-block heuristic (no model load)
- **Speak** responses in your chosen language via the browser's `SpeechSynthesis`
  or the AI4Bharat Parler-TTS model

### Powered by AI4Bharat (IIT Madras)
| Capability | Model | HuggingFace ID |
|------------|-------|----------------|
| Translation | IndicTrans2 (200M dist) | `ai4bharat/indictrans2-en-indic-dist-200M` |
| Reverse Translation | IndicTrans2 (200M dist) | `ai4bharat/indictrans2-indic-en-dist-200M` |
| Speech Recognition | IndicConformer | `ai4bharat/indic-conformer-600m-multilingual` |
| Speech Synthesis | Indic-Parler-TTS | `ai4bharat/indic-parler-tts` |
| Transliteration | IndicXlit | `ai4bharat-transliteration` (PyPI) |

(Plus `faster-whisper` for English STT and `pyttsx3` / macOS `say` for English TTS.)

---

## Quick Start

```bash
git clone https://example.com/super-nova.git
cd super-nova
./setup.sh                 # installs core deps (whisper, pyttsx3, fastapi)
pip install -r indic_requirements.txt    # optional: AI4Bharat models
python server.py           # starts dashboard on http://localhost:8765
```

**CLI mode** (no browser):
```bash
python nova.py             # wake-word loop
python ptt.py              # push-to-talk
```

**Smoke tests** (5 seconds, no model loads):
```bash
pip install pytest
python -m pytest tests/test_smoke.py -v
```

**Slow integration tests** (downloads ~1.5GB of AI4Bharat models on first run):
```bash
python -m pytest tests/test_integration.py -m slow -v
```

---

## Commands

| Category | Examples |
|----------|----------|
| Conversation | "hello", "thank you", "who are you", "goodbye" |
| Time / Date | "what is the time", "today's date" |
| System | "battery", "cpu", "lock screen" |
| Media | "volume up", "mute", "next track", "play / pause" |
| Apps | "open chrome", "launch spotify" |
| Web | "search for python tutorials", "go to github.com" |
| Files | "open file ~/Desktop/notes.md", "find file invoice", "list files in ~/Downloads" |
| Calculator | "calculate 15 plus 27", "what is 12 times 8" |
| Weather | "weather", "weather in mumbai" |
| Jokes | "tell me a joke" |
| Automation | "screenshot", "type hello world" |
| Help | "help", "what can you do" |

Say **"Hey Nova, …"** to issue any of the above hands-free.

---

## Supported Languages

| Code | English | Native | Script |
|------|---------|--------|--------|
| en   | English   | English      | Latin |
| hi   | Hindi     | हिन्दी       | Devanagari |
| bn   | Bengali   | বাংলা        | Bengali |
| ta   | Tamil     | தமிழ்        | Tamil |
| te   | Telugu    | తెలుగు       | Telugu |
| kn   | Kannada   | ಕನ್ನಡ        | Kannada |
| ml   | Malayalam | മലയാളം      | Malayalam |
| mr   | Marathi   | मराठी        | Devanagari |
| gu   | Gujarati  | ગુજરાતી      | Gujarati |
| pa   | Punjabi   | ਪੰਜਾਬੀ        | Gurmukhi |
| or   | Odia      | ଓଡ଼ିଆ         | Odia |
| as   | Assamese  | অসমীয়া      | Bengali |
| ur   | Urdu      | اردو         | Arabic |
| ne   | Nepali    | नेपाली       | Devanagari |
| sd   | Sindhi    | سنڌي         | Arabic |
| ks   | Kashmiri  | کٲشُر        | Arabic |
| sa   | Sanskrit  | संस्कृतम्     | Devanagari |
| mai  | Maithili  | मैथिली       | Devanagari |
| kok  | Konkani   | कोंकणी       | Devanagari |
| doi  | Dogri     | डोगरी        | Devanagari |
| brx  | Bodo      | बड़ो          | Devanagari |
| mni  | Manipuri  | ꯃꯩꯇꯩꯂꯣꯟ      | Meetei |
| sat  | Santali   | ᱥᱟᱱᱛᱟᱲᱤ      | Ol Chiki |

23 total — English plus the 22 official languages of the 8th Schedule of the Indian Constitution.

---

## Architecture

```
                ┌────────────────┐
   browser ◄──► │  static/*.js   │  (push-to-talk + waveform + lang picker)
                └──────┬─────────┘
                       │ WebSocket / HTTP
                       ▼
                ┌──────────────────────────┐
                │   server.py  (FastAPI)   │
                │   /command  /transcribe  │
                │   /languages /translate  │
                │   /transliterate /detect │
                └──────┬───────────────────┘
                       │
        ┌──────────────┼──────────────────────────────┐
        ▼              ▼                              ▼
  ┌──────────┐  ┌─────────────┐              ┌──────────────────┐
  │ engine/  │  │  actions.py │   skills/    │  indic/          │
  │  stt vad │  │   regex     │  apps/web/   │  translator      │
  │  tts wake│  │  dispatcher │  files/info  │  transliterator  │
  └──────────┘  └─────────────┘  ...         │  lang_detect     │
                                              └──────────────────┘
                                                       │
                                              ┌──────────────────┐
                                              │  AI4Bharat models │
                                              │  IndicTrans2,     │
                                              │  IndicConformer,  │
                                              │  Parler-TTS,      │
                                              │  IndicXlit        │
                                              └──────────────────┘
```

Design principles:

1. **Lazy loading** — heavy models are imported inside their `_load()` methods,
   so `import indic` is cheap and never triggers a download.
2. **Soft fallbacks** — every optional dep is wrapped in `try / except ImportError`
   so the dashboard runs even when only English is configured.
3. **CPU-first** — distilled 200M models work on a laptop; CUDA is auto-detected.

---

## HTTP API

| Method | Path | Body | Returns |
|--------|------|------|---------|
| GET    | `/health` | — | `{"status": "ok"}` |
| GET    | `/languages` | — | `[{"code","name","native","script","it2"}, ...]` |
| POST   | `/command` | `{"text", "speak", "language"}` | `{"response", "command"}` |
| POST   | `/transcribe` | multipart audio file | `{"text", "samples"}` |
| POST   | `/translate` | `{"text","src","tgt"}` | `{"text","src","tgt"}` |
| POST   | `/transliterate` | `{"text","target","direction"}` | `{"result"}` |
| POST   | `/detect` | `{"text"}` | `{"language","text"}` |
| GET    | `/history?limit=N` | — | `{"history": [...]}` |
| GET    | `/facts` | — | `{"facts": {...}}` |
| GET    | `/reminders` | — | `{"reminders": [...]}` |
| WS     | `/ws` | streaming audio | events: `transcript`, `response`, `error` |

---

## Repository Layout

```
super-nova/
├── nova.py                  # CLI wake-word loop
├── ptt.py                   # CLI push-to-talk
├── server.py                # FastAPI dashboard
├── actions.py               # regex command dispatcher
├── memory.py                # SQLite-backed history / facts / reminders
├── engine/                  # stt, tts, vad, wake, recorder
├── skills/                  # apps, web, system, media, info, files, automation
├── indic/                   # languages, lang_detect, translator, transliterator
├── static/                  # index.html, app.js, style.css (dashboard UI)
└── tests/
    ├── test_smoke.py        # fast — runs in < 5 seconds
    └── test_integration.py  # slow — pytest -m slow
```

---

## License

MIT — fully open source. AI4Bharat models are also open-source and published
by the IIT Madras AI4Bharat group.

