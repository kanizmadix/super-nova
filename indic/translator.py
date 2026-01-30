"""Indic translation wrapper."""


class Translator:
    def __init__(self):
        self.toolkit = None

    def translate(self, text, src, tgt):
        try:
            from IndicTransToolkit import IndicProcessor
            self.toolkit = IndicProcessor()
        except ImportError:
            try:
                from googletrans import Translator as GT
                return GT().translate(text, src=src, dest=tgt).text
            except Exception:
                return text
        return text
