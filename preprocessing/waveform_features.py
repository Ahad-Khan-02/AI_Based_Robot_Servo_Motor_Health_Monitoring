"""
==========================================================
Waveform Feature Extraction
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Extracts statistical and signal-processing features
from sliding window data.
"""

from blinker import signal
import numpy as np
import pandas as pd

from scipy.stats import skew, kurtosis, entropy


class WaveformFeatureExtractor:

    """
    Extract waveform features from a 1D signal.
    """

    def __init__(self):

        pass

    # =====================================================
    # Basic Statistics
    # =====================================================

    def mean(self, signal):

        return np.mean(signal)

    def median(self, signal):

        return np.median(signal)

    def std(self, signal):

        return np.std(signal)

    def variance(self, signal):

        return np.var(signal)

    def minimum(self, signal):

        return np.min(signal)

    def maximum(self, signal):

        return np.max(signal)

    def peak_to_peak(self, signal):

        return np.ptp(signal)

    # =====================================================
    # Signal Features
    # =====================================================

    def rms(self, signal):

        return np.sqrt(np.mean(np.square(signal)))

    def energy(self, signal):

        return np.sum(np.square(signal))

    def mean_absolute_value(self, signal):

        return np.mean(np.abs(signal))
    
    def mad(self, signal):
        mad = np.median(
        np.abs(signal - np.median(signal))
        )
        return mad

    # =====================================================
    # Shape Features
    # =====================================================

    def crest_factor(self, signal):

        rms = self.rms(signal)

        if rms == 0:
            return 0

        return np.max(np.abs(signal)) / rms

    def shape_factor(self, signal):

        mav = self.mean_absolute_value(signal)

        if mav == 0:
            return 0

        return self.rms(signal) / mav

    def impulse_factor(self, signal):

        mav = self.mean_absolute_value(signal)

        if mav == 0:
            return 0

        return np.max(np.abs(signal)) / mav
    
    def coefficient_of_variation(self, signal):

        mean = np.mean(signal)

        if mean == 0:
            return 0

        return np.std(signal) / mean


    def range(self, signal):

        return np.max(signal) - np.min(signal)


    def zero_crossings(self, signal):

        return np.sum(np.diff(np.sign(signal)) != 0)


    def iqr(self, signal):

        return np.percentile(signal, 75) - np.percentile(signal, 25)

    # =====================================================
    # Distribution Features
    # =====================================================

    def skewness(self, signal):

        value = skew(signal)

        return np.nan_to_num(value)

    def kurtosis(self, signal):

        value = kurtosis(signal)

        return np.nan_to_num(value)

    def entropy(self, signal):

        hist, _ = np.histogram(signal, bins=10)
        hist = hist / np.sum(hist)

        return entropy(hist + 1)

    # =====================================================
    # Trend Features
    # =====================================================

    def slope(self, signal):
        if len(signal) < 2:
            return 0

        x = np.arange(len(signal))

        m, _ = np.polyfit(x, signal, 1)

        return m

    # =====================================================
    # Main Feature Extraction
    # =====================================================

    def extract_features(self, signal):

        signal = np.asarray(signal)

        features = {

            "mean": self.mean(signal),

            "median": self.median(signal),

            "std": self.std(signal),

            "variance": self.variance(signal),

            "min": self.minimum(signal),

            "max": self.maximum(signal),

            "peak_to_peak": self.peak_to_peak(signal),

            "rms": self.rms(signal),

            "energy": self.energy(signal),

            "mav": self.mean_absolute_value(signal),

            "crest_factor": self.crest_factor(signal),

            "shape_factor": self.shape_factor(signal),

            "impulse_factor": self.impulse_factor(signal),

            "skewness": self.skewness(signal),

            "kurtosis": self.kurtosis(signal),

            "entropy": self.entropy(signal),

            "slope": self.slope(signal),

            "coefficient_of_variation": self.coefficient_of_variation(signal),

            "range": self.range(signal),

            "iqr": self.iqr(signal),

            "zero_crossings": self.zero_crossings(signal),

        }

        return features