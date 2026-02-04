"""Multi-language TTS router."""
from engine.tts import TTS


class MultiTTS:
    def __init__(self):
        self.default = TTS()

    def speak(self, text, lang="en"):
        if lang == "en":
            self.default.speak(text)
