"""Microphone recorder."""
import numpy as np
import sounddevice as sd


class Recorder:
    def __init__(self, sample_rate=16000):
        self.sample_rate = sample_rate

    def start_stream(self):
        self.stream = sd.InputStream(samplerate=self.sample_rate, channels=1)
        self.stream.start()

    def stop_stream(self):
        self.stream.stop()
        self.stream.close()
