"""Nova engine package — STT, TTS, VAD, recorder, wake word.

Submodules are NOT eagerly imported, so you can `from engine.wake import ...`
without dragging in numpy / faster-whisper / sounddevice.
"""

__all__ = ["stt", "tts", "vad", "recorder", "wake"]
