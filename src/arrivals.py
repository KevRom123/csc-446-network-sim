"""
arrivals.py  —  Non-Homogeneous Poisson arrivals into Node 1.
Owner: B (Kevin)

The arrival rate goes up and down like a wave (busy / quiet), see rate(t).

THINNING (how arrivals are made):
  1. make a candidate arrival at the busiest (peak) rate
  2. keep it with chance rate(t) / peak
  3. if thrown away, try the next one (time keeps moving forward)
"""
import math
from src import config


def rate(t: float) -> float:
    #Arrival rate (pkt/ms) at time t: a wave between BASE and PEAK,
    #one full up-and-down every NHPP_PERIOD ms.
    mid = (config.NHPP_BASE_RATE + config.NHPP_PEAK_RATE) / 2
    amp = (config.NHPP_PEAK_RATE - config.NHPP_BASE_RATE) / 2
    return mid + amp * math.sin(2 * math.pi * t / config.NHPP_PERIOD)


class NHPPArrivals:
    def __init__(self, streams):
        self.g = streams.arrival
        self.peak = config.NHPP_PEAK_RATE

    def next_arrival(self, t_now: float) -> float:
        #Time of the next real arrival after t_now (ms).
        t = t_now
        while True:
            t += self.g.exponential(1.0 / self.peak)
            if self.g.random() <= rate(t) / self.peak:
                return t