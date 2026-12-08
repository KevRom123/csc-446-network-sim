"""
test_arrivals.py  —  checks NHPP thinning against the rate function.
Owner: B (Kevin)

Run from repo root:
    py -m tests.test_arrivals          # checks
    py -m tests.test_arrivals --plot   # also saves output/arrival_rate.png
"""
import sys
import numpy as np

from src import config
from src.arrivals import NHPPArrivals, rate
from src.distributions import Streams

T = 10 * config.NHPP_PERIOD     # 10 full cycles
BIN = 500.0                     # ms per bin


def make_arrivals(seed=1):
    arr = NHPPArrivals(Streams(seed))
    times, t = [], 0.0
    while True:
        t = arr.next_arrival(t)
        if t > T:
            return np.array(times)
        times.append(t)


def test_total_count():
    """Over whole cycles, average rate = middle of the wave."""
    times = make_arrivals()
    mid = (config.NHPP_BASE_RATE + config.NHPP_PEAK_RATE) / 2
    assert abs(len(times) / T - mid) / mid < 0.02, (len(times) / T, mid)


def test_follows_wave():
    """Arrivals per bin should track rate(t)."""
    times = make_arrivals()
    edges = np.arange(0, T + BIN, BIN)
    counts, _ = np.histogram(times, edges)
    mids = (edges[:-1] + edges[1:]) / 2
    expected = np.array([rate(m) for m in mids]) * BIN
    assert np.corrcoef(counts, expected)[0, 1] > 0.8


def plot(path="output/arrival_rate.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    times = make_arrivals()
    edges = np.arange(0, 2 * config.NHPP_PERIOD + BIN, BIN)
    counts, _ = np.histogram(times, edges)
    mids = (edges[:-1] + edges[1:]) / 2
    plt.figure(figsize=(9, 4))
    plt.bar(mids, counts / BIN, width=BIN, alpha=0.5, label="simulated")
    plt.plot(mids, [rate(m) for m in mids], "r", lw=2, label="rate(t)")
    plt.xlabel("time (ms)")
    plt.ylabel("arrivals per ms")
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    print(f"saved {path}")


if __name__ == "__main__":
    test_total_count()
    print("PASS  test_total_count")
    test_follows_wave()
    print("PASS  test_follows_wave")
    if "--plot" in sys.argv:
        plot()