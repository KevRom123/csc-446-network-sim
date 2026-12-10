"""
arrivals.py  —  Non-Homogeneous Poisson arrivals into Node 1.
Owner: B (Kevin)

Rate: one compressed peak hour (per the prof): modest -> high -> modest.
  - warm-up + first 16 s of the run: modest
  - next 16 s: peak
  - rest: modest

Method (lecture notes 3.4.3-3.4.4, Theorem 3.22, time-change):
  1. big_lambda(t) = expected arrivals by time t (area under the rate)
  2. step a rate-1 Poisson clock: s_next = s_now - ln(U)
  3. convert back to real time: t_next = big_lambda_inv(s_next)
"""
import math
from src import config


def peak_times():
    start = config.WARMUP + config.PEAK_START
    return start, start + config.PEAK_LENGTH


def rate(t):
    a, b = peak_times()
    if a <= t < b:
        return config.NHPP_PEAK_RATE
    return config.NHPP_BASE_RATE


def big_lambda(t):
    a, b = peak_times()
    lo, hi = config.NHPP_BASE_RATE, config.NHPP_PEAK_RATE
    if t < a:
        return lo * t
    if t < b:
        return lo * a + hi * (t - a)
    return lo * a + hi * (b - a) + lo * (t - b)


def big_lambda_inv(s):
    a, b = peak_times()
    lo, hi = config.NHPP_BASE_RATE, config.NHPP_PEAK_RATE
    s_a = lo * a
    s_b = s_a + hi * (b - a)
    if s < s_a:
        return s / lo
    if s < s_b:
        return a + (s - s_a) / hi
    return b + (s - s_b) / lo


class NHPPArrivals:
    def __init__(self, streams):
        self.g = streams.arrival

    def next_arrival(self, t_now):
        u = 1.0 - self.g.random()
        s = big_lambda(t_now) - math.log(u)
        return big_lambda_inv(s)