"""
arrivals.py  —  Non-Homogeneous Poisson arrivals into Node 1.
Owner: B (Kevin)

Rate: busy/quiet blocks. First half of each cycle at PEAK, second half at BASE.

Method (lecture notes 3.4.3-3.4.4, Theorem 3.22, time-change):
  1. big_lambda(t) = expected arrivals by time t (area under the rate)
  2. step a rate-1 Poisson clock: s_next = s_now - ln(U)
  3. convert back to real time: t_next = big_lambda_inv(s_next)
"""
import math
from src import config

HALF = config.NHPP_PERIOD / 2


def rate(t):
    if (t % config.NHPP_PERIOD) < HALF:
        return config.NHPP_PEAK_RATE
    return config.NHPP_BASE_RATE

def big_lambda(t):
    per_cycle = HALF * (config.NHPP_PEAK_RATE + config.NHPP_BASE_RATE)
    k, p = divmod(t, config.NHPP_PERIOD)
    if p < HALF:
        part = config.NHPP_PEAK_RATE * p
    else:
        part = config.NHPP_PEAK_RATE * HALF + config.NHPP_BASE_RATE * (p - HALF)
    return k * per_cycle + part

def big_lambda_inv(s):
    per_cycle = HALF * (config.NHPP_PEAK_RATE + config.NHPP_BASE_RATE)
    k, r = divmod(s, per_cycle)
    busy = config.NHPP_PEAK_RATE * HALF
    if r < busy:
        p = r / config.NHPP_PEAK_RATE
    else:
        p = HALF + (r - busy) / config.NHPP_BASE_RATE
    return k * config.NHPP_PERIOD + p


class NHPPArrivals:
    def __init__(self, streams):
        self.g = streams.arrival
    def next_arrival(self, t_now):
        u = 1.0 - self.g.random()
        s = big_lambda(t_now) - math.log(u)
        return big_lambda_inv(s)