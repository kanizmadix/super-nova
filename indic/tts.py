"""Indic TTS wrapper."""


class IndicTTS:
    def __init__(self):
        self.model = None

    def load_parler(self):
        try:
            from parler_tts import ParlerTTSForConditionalGeneration
            self.model = ParlerTTSForConditionalGeneration.from_pretrained("ai4bharat/indic-parler-tts")
        except ImportError:
            pass

    def synth(self, text, lang):
        return None
