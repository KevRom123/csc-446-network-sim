"""
arrivals.py  —  Non-Homogeneous Poisson arrivals into Node 1.
Owner: B

PLACEHOLDER: plain Poisson at the base rate, so the engine runs on Day 1.
TODO(B): replace with THINNING:
  1. draw candidate gap from Exp(peak rate)
  2. accept candidate time t with prob rate(t) / peak rate
  3. repeat until accepted
"""
import math
from src import config


def rate(t: float) -> float:
    """Arrival rate (pkt/ms) at time t. TODO(B/group): confirm the shape on Day 1."""
    mid = (config.NHPP_BASE_RATE + config.NHPP_PEAK_RATE) / 2
    amp = (config.NHPP_PEAK_RATE - config.NHPP_BASE_RATE) / 2
    return mid + amp * math.sin(2 * math.pi * t / config.NHPP_PERIOD)


class NHPPArrivals:
    def __init__(self, streams):
        self.g = streams.arrival

    def next_arrival(self, t_now: float) -> float:
        # PLACEHOLDER: homogeneous Poisson
        return t_now + self.g.exponential(1.0 / config.NHPP_BASE_RATE)
