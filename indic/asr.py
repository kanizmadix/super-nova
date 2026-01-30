"""Indic ASR wrapper."""


class IndicASR:
    def __init__(self):
        self.model = None

    def load_conformer(self):
        from nemo.collections.asr.models import EncDecCTCModel
        self.model = EncDecCTCModel.from_pretrained("nvidia/conformer-indic")

    def transcribe(self, wav, lang):
        return ""
