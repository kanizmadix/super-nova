"""FastAPI web dashboard for Nova.

Run with::

    python server.py

Then open http://localhost:8765
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import tempfile
import threading
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

# ---- Optional / soft imports -------------------------------------------- #

try:
    from fastapi import (
        FastAPI,
        File,
        Request,
        UploadFile,
        WebSocket,
        WebSocketDisconnect,
    )
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
    from fastapi.staticfiles import StaticFiles
except ImportError:
    print("❌ FastAPI not installed. Run: pip install -r requirements_extra.txt")
    raise

# Make sure we can import sibling modules whether server.py is invoked
# directly (`python server.py`) or as a module.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from memory import get_default_memory  # noqa: E402

# Engine modules — soft import with stubs.
try:
    from engine.stt import WhisperSTT  # type: ignore
except Exception as e:  # pragma: no cover
    print(f"⚠️  engine.stt unavailable ({e}); STT will return empty strings.")

    class WhisperSTT:  # type: ignore
        def __init__(self, *a, **kw): ...
        def transcribe(self, audio, sample_rate: int = 16000) -> str:
            return ""

try:
    from engine.tts import speak  # type: ignore
except Exception as e:  # pragma: no cover
    print(f"⚠️  engine.tts unavailable ({e}); using print-only speak.")

    def speak(text: str, blocking: bool = True) -> None:  # type: ignore
        print(f"🔊 Nova: {text}")

# actions.py is owned by another agent — soft import.
try:
    from actions import handle_command  # type: ignore
except Exception as e:  # pragma: no cover
    print(f"⚠️  actions.handle_command unavailable ({e}); using echo stub.")

    def handle_command(text: str) -> str:  # type: ignore
        return f"(stub) I heard: {text}"


# ---- App setup ---------------------------------------------------------- #

app = FastAPI(title="Nova Dashboard", version="1.0.0")
memory = get_default_memory()
_stt = WhisperSTT()
_stt_lock = threading.Lock()

STATIC_DIR = _HERE / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ---- Helpers ------------------------------------------------------------ #

def _decode_audio_bytes(raw: bytes) -> np.ndarray:
    """Best-effort decode of an uploaded audio blob to float32 mono @16kHz.

    Tries (in order): WAV via stdlib ``wave`` → ``soundfile`` → ``pydub``.
    Returns float32 mono in [-1, 1] at 16 kHz, or an empty array.
    """
    if not raw:
        return np.zeros(0, dtype=np.float32)

    # 1) stdlib wave (works for plain PCM WAV)
    try:
        with wave.open(io.BytesIO(raw), "rb") as w:
            n = w.getnframes()
            sr = w.getframerate()
            ch = w.getnchannels()
            sw = w.getsampwidth()
            frames = w.readframes(n)
        if sw == 2:
            audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        elif sw == 4:
            audio = np.frombuffer(frames, dtype=np.int32).astype(np.float32) / 2147483648.0
        elif sw == 1:
            audio = (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128) / 128.0
        else:
            audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            audio = audio.reshape(-1, ch).mean(axis=1)
        return _resample(audio, sr, 16000)
    except Exception:
        pass

    # 2) soundfile (handles WAV/FLAC/OGG)
    try:
        import soundfile as sf  # type: ignore
        data, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
        if data.ndim > 1:
            data = data.mean(axis=1)
        return _resample(data.astype(np.float32, copy=False), sr, 16000)
    except Exception:
        pass

    # 3) pydub (handles webm/opus/mp3 if ffmpeg available)
    try:
        from pydub import AudioSegment  # type: ignore
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
            tf.write(raw)
            tmp_path = tf.name
        try:
            seg = AudioSegment.from_file(tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        seg = seg.set_channels(1).set_frame_rate(16000).set_sample_width(2)
        samples = np.array(seg.get_array_of_samples(), dtype=np.int16)
        return samples.astype(np.float32) / 32768.0
    except Exception as e:
        print(f"⚠️  Could not decode audio ({e}).")
        return np.zeros(0, dtype=np.float32)


def _resample(audio: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    ratio = sr_out / float(sr_in)
    n = int(round(audio.size * ratio))
    if n <= 0:
        return np.zeros(0, dtype=np.float32)
    x_old = np.linspace(0.0, 1.0, num=audio.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=n, endpoint=False)
    return np.interp(x_new, x_old, audio).astype(np.float32, copy=False)


def _transcribe(audio: np.ndarray) -> str:
    if audio is None or audio.size == 0:
        return ""
    with _stt_lock:
        try:
            return _stt.transcribe(audio, sample_rate=16000) or ""
        except Exception as e:
            print(f"❌ STT failed: {e}")
            return ""


def _process_command(text: str, speak_response: bool = False) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    try:
        response = handle_command(text)
    except Exception as e:
        response = f"Error: {e}"
    response = str(response or "")
    memory.add_history(text, response)
    if speak_response and response:
        try:
            speak(response, blocking=False)
        except Exception as e:
            print(f"⚠️  speak failed: {e}")
    return response


# ---- HTTP routes -------------------------------------------------------- #

@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        return HTMLResponse("<h1>Nova</h1><p>static/index.html missing.</p>")
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


@app.post("/command")
async def post_command(payload: Dict[str, Any]) -> JSONResponse:
    text = (payload or {}).get("text", "")
    speak_it = bool((payload or {}).get("speak", False))
    response = await asyncio.to_thread(_process_command, text, speak_it)
    return JSONResponse({"response": response, "command": text})


@app.post("/transcribe")
async def post_transcribe(file: UploadFile = File(...)) -> JSONResponse:
    raw = await file.read()
    audio = await asyncio.to_thread(_decode_audio_bytes, raw)
    text = await asyncio.to_thread(_transcribe, audio)
    return JSONResponse({"text": text, "samples": int(audio.size)})


@app.get("/history")
async def get_history(limit: int = 50) -> JSONResponse:
    items = memory.get_history(limit=limit)
    return JSONResponse({"history": items})


@app.get("/facts")
async def get_facts() -> JSONResponse:
    return JSONResponse({"facts": memory.list_facts()})


@app.get("/reminders")
async def get_reminders() -> JSONResponse:
    return JSONResponse({"reminders": memory.get_reminders()})


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"})


# ---- Multilingual endpoints (AI4Bharat) --------------------------------- #

@app.get("/languages")
async def list_languages_endpoint() -> JSONResponse:
    """Return the list of supported languages (English + 22 Indian)."""
    try:
        from indic.languages import LANGUAGES
        out = [{"code": k, **v} for k, v in LANGUAGES.items()]
        return JSONResponse(out)
    except ImportError:
        return JSONResponse([
            {"code": "en", "name": "English", "native": "English",
             "script": "Latin", "it2": "eng_Latn"}
        ])


@app.post("/translate")
async def translate_endpoint(payload: Dict[str, Any]) -> JSONResponse:
    payload = payload or {}
    text = payload.get("text", "")
    src = payload.get("src", "en")
    tgt = payload.get("tgt", "hi")
    if not text:
        return JSONResponse({"text": "", "src": src, "tgt": tgt})
    try:
        from indic.translator import translate as _translate  # type: ignore
        result = await asyncio.to_thread(_translate, text, src=src, tgt=tgt)
        return JSONResponse({"text": result, "src": src, "tgt": tgt})
    except Exception as e:
        return JSONResponse({
            "error": str(e),
            "hint": "Install indic_requirements.txt to enable translation.",
        })


@app.post("/transliterate")
async def transliterate_endpoint(payload: Dict[str, Any]) -> JSONResponse:
    payload = payload or {}
    text = payload.get("text", "")
    target = payload.get("target", "hi")
    direction = payload.get("direction", "to_indic")
    if not text:
        return JSONResponse({"result": ""})
    try:
        from indic.transliterator import IndicTransliterator  # type: ignore
        xlit = IndicTransliterator()
        if direction == "to_indic":
            res = await asyncio.to_thread(xlit.to_indic, text, target)
        else:
            res = await asyncio.to_thread(xlit.to_roman, text, target)
        return JSONResponse({"result": res, "target": target, "direction": direction})
    except Exception as e:
        return JSONResponse({
            "error": str(e),
            "hint": "Install ai4bharat-transliteration to enable this feature.",
        })


@app.post("/detect")
async def detect_endpoint(payload: Dict[str, Any]) -> JSONResponse:
    payload = payload or {}
    text = payload.get("text", "")
    if not text:
        return JSONResponse({"language": "en", "text": ""})
    try:
        from indic.lang_detect import detect_language
        lang = detect_language(text)
        return JSONResponse({"language": lang, "text": text})
    except Exception as e:
        return JSONResponse({"error": str(e)})


# ---- WebSocket ---------------------------------------------------------- #

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    audio_buf: List[np.ndarray] = []
    try:
        await ws.send_text(json.dumps({"event": "ready"}))
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                break

            if "bytes" in msg and msg["bytes"] is not None:
                # Expect 16kHz mono float32 chunks from the client.
                try:
                    chunk = np.frombuffer(msg["bytes"], dtype=np.float32)
                    if chunk.size:
                        audio_buf.append(chunk)
                except Exception as e:
                    await ws.send_text(json.dumps({"event": "error", "error": str(e)}))
                continue

            if "text" in msg and msg["text"] is not None:
                try:
                    payload = json.loads(msg["text"])
                except json.JSONDecodeError:
                    payload = {"event": "raw", "text": msg["text"]}

                event = payload.get("event")

                if event == "end":
                    if audio_buf:
                        audio = np.concatenate(audio_buf).astype(np.float32, copy=False)
                    else:
                        audio = np.zeros(0, dtype=np.float32)
                    audio_buf = []

                    text = await asyncio.to_thread(_transcribe, audio)
                    await ws.send_text(json.dumps({"event": "transcript", "text": text}))

                    if text:
                        response = await asyncio.to_thread(_process_command, text, False)
                        await ws.send_text(
                            json.dumps(
                                {"event": "response", "command": text, "response": response}
                            )
                        )
                elif event == "command":
                    cmd = str(payload.get("text") or "")
                    speak_it = bool(payload.get("speak", False))
                    response = await asyncio.to_thread(_process_command, cmd, speak_it)
                    await ws.send_text(
                        json.dumps(
                            {"event": "response", "command": cmd, "response": response}
                        )
                    )
                elif event == "reset":
                    audio_buf = []
                    await ws.send_text(json.dumps({"event": "reset_ok"}))
                elif event == "ping":
                    await ws.send_text(json.dumps({"event": "pong"}))
    except WebSocketDisconnect:
        return
    except Exception as e:
        try:
            await ws.send_text(json.dumps({"event": "error", "error": str(e)}))
        except Exception:
            pass


# ---- Entrypoint --------------------------------------------------------- #

def main() -> None:
    try:
        import uvicorn
    except ImportError:
        print("❌ uvicorn not installed. Run: pip install -r requirements_extra.txt")
        sys.exit(1)

    host = os.environ.get("NOVA_HOST", "127.0.0.1")
    port = int(os.environ.get("NOVA_PORT", "8765"))
    print(f"🚀 Nova dashboard starting at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()

# tweak
