"""
==========================================================
Sliding Window Buffer
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Maintains a fixed-size sliding window of the most recent
robot samples for real-time waveform analysis.
"""

from collections import deque
from typing import List, Dict, Optional

import pandas as pd


class SlidingWindow:
    """
    Fixed-size sliding window for robot telemetry.

    Each element is one robot sample (dictionary).

    Example
    -------
    window = SlidingWindow(window_size=20)

    window.add_sample(sample)

    if window.is_full():
        df = window.get_dataframe()
    """

    def __init__(self, window_size: int = 20):

        self.window_size = window_size

        self.buffer = deque(maxlen=window_size)

    # ======================================================
    # Add Sample
    # ======================================================

    def add_sample(self, sample: Dict):

        """
        Add a new robot sample.

        Parameters
        ----------
        sample : dict
            One row of robot telemetry.
        """

        self.buffer.append(sample)

    # ======================================================
    # Window Status
    # ======================================================

    def is_full(self) -> bool:
        """
        Returns True when the window has enough samples
        for prediction.
        """

        return len(self.buffer) == self.window_size

    # ======================================================
    # Window Length
    # ======================================================

    def __len__(self):

        return len(self.buffer)

    # ======================================================
    # Clear Buffer
    # ======================================================

    def clear(self):

        """
        Empty the buffer.
        """

        self.buffer.clear()

    # ======================================================
    # Latest Sample
    # ======================================================

    def latest(self) -> Optional[Dict]:

        """
        Returns latest robot sample.
        """

        if len(self.buffer) == 0:
            return None

        return self.buffer[-1]

    # ======================================================
    # Oldest Sample
    # ======================================================

    def oldest(self) -> Optional[Dict]:

        if len(self.buffer) == 0:
            return None

        return self.buffer[0]

    # ======================================================
    # DataFrame
    # ======================================================

    def get_dataframe(self) -> pd.DataFrame:

        """
        Convert sliding window into DataFrame.
        """

        return pd.DataFrame.from_records(self.buffer)

    # ======================================================
    # Dictionary
    # ======================================================

    def get_samples(self) -> List[Dict]:

        return list(self.buffer)

    # ======================================================
    # Information
    # ======================================================

    def info(self):

        return {

            "window_size": self.window_size,

            "current_size": len(self.buffer),

            "is_full": self.is_full()

        }

    # ======================================================
    # String Representation
    # ======================================================

    def __repr__(self):

        return (
            f"SlidingWindow("
            f"{len(self.buffer)}/{self.window_size}"
            f")"
        )
    

