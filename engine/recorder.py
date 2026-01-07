"""Microphone recorder."""
import numpy as np


class Recorder:
    def __init__(self, sample_rate=16000):
        self.sample_rate = sample_rate
