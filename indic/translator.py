"""Indic translation wrapper."""


class Translator:
    def __init__(self):
        self.toolkit = None

    def translate(self, text, src, tgt):
        try:
            from IndicTransToolkit import IndicProcessor
            self.toolkit = IndicProcessor()
        except ImportError:
            return text
        return text
