"""Energy-based Voice Activity Detection — no external models."""

from __future__ import annotations

import numpy as np


def rms(audio: np.ndarray) -> float:
    """Root mean square energy of an audio chunk."""
    if audio is None or len(audio) == 0:
        return 0.0
    a = audio.astype(np.float32)
    return float(np.sqrt(np.mean(a * a) + 1e-12))


class EnergyVAD:
    """Simple energy-based VAD with adaptive noise floor.

    Threshold: max(min_threshold, multiplier * noise_floor)
    """

    def __init__(
        self,
        min_threshold: float = 0.01,
        multiplier: float = 3.0,
        noise_floor: float = 0.005,
    ):
        self.min_threshold = float(min_threshold)
        self.multiplier = float(multiplier)
        self.noise_floor = float(noise_floor)

    @property
    def threshold(self) -> float:
        return max(self.min_threshold, self.multiplier * self.noise_floor)

    def calibrate(self, samples: list[np.ndarray]) -> float:
        """Set noise floor from a list of 'silent' chunks. Returns new floor."""
        if not samples:
            return self.noise_floor
        energies = [rms(s) for s in samples]
        # Use the median to avoid outlier spikes
        self.noise_floor = float(np.median(energies)) if energies else self.noise_floor
        # Guard against ridiculous floors
        if self.noise_floor < 1e-5:
            self.noise_floor = 1e-5
        return self.noise_floor

    def is_speech(self, chunk: np.ndarray) -> bool:
        return rms(chunk) > self.threshold
