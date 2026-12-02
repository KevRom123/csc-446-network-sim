"""
warmup.py  —  Welch's method to pick the warm-up period.
Owner: B

Idea:
  1. Run R pilot reps, record some output over time (e.g. latency per time bin).
  2. Average across reps -> one curve.
  3. Smooth it with a moving average of window w.
  4. Warm-up = where the smoothed curve flattens out.
Put the chosen value into config.WARMUP.
"""
import numpy as np


def welch(series: np.ndarray, w: int) -> np.ndarray:
    """
    series: shape (R reps, m time bins)
    w:      moving-average half-window
    returns smoothed curve (length m - w)
    TODO(B): implement (see lecture notes for the edge rule for i <= w)
    """
    raise NotImplementedError


def plot_welch(smoothed: np.ndarray, bin_width_ms: float, out_path: str):
    """TODO(B): plot smoothed curve vs time, save PNG for the report."""
    raise NotImplementedError
