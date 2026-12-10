"""
test_arrivals.py  —  checks NHPP arrivals against the rate function.
Owner: B (Kevin)

Run from repo root:
    py -m tests.test_arrivals          # checks
    py -m tests.test_arrivals --plot   # also saves output/arrival_rate.png
"""
import sys
import numpy as np

from src import config
from src.arrivals import NHPPArrivals, rate, big_lambda, big_lambda_inv, peak_times
from src.distributions import Streams

REPS = 50
END = config.WARMUP + config.RUN_LENGTH


def make_arrivals(seed):
    arr = NHPPArrivals(Streams(seed))
    times, t = [], 0.0
    while True:
        t = arr.next_arrival(t)
        if t > END:
            return np.array(times)
        times.append(t)


def test_inverse():
    """big_lambda_inv undoes big_lambda."""
    for t in np.linspace(0, END, 1000):
        assert abs(big_lambda_inv(big_lambda(t)) - t) < 1e-6


def test_counts_per_block():
    """Average arrivals in each 16 s block of the run = rate x 16 s (within 2%)."""
    a, b = peak_times()
    blocks = [(config.WARMUP, a), (a, b), (b, END)]
    counts = np.zeros(3)
    for r in range(REPS):
        times = make_arrivals(r)
        for i, (lo, hi) in enumerate(blocks):
            counts[i] += ((times >= lo) & (times < hi)).sum()
    counts /= REPS
    for (lo, hi), c in zip(blocks, counts):
        expected = rate(lo) * (hi - lo)
        assert abs(c - expected) / expected < 0.02, (lo, hi, c, expected)


def plot(path="output/arrival_rate.png", bin_ms=1000.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    edges = np.arange(0, END + bin_ms, bin_ms)
    counts = np.zeros(len(edges) - 1)
    for r in range(REPS):
        c, _ = np.histogram(make_arrivals(r), edges)
        counts += c
    mids = (edges[:-1] + edges[1:]) / 2
    plt.figure(figsize=(9, 4))
    plt.bar(mids / 1000, counts / REPS / bin_ms, width=bin_ms / 1000, alpha=0.5, label="simulated (avg of 50 runs)")
    plt.plot(mids / 1000, [rate(m) for m in mids], "r", lw=2, label="rate(t)")
    plt.axvline(config.WARMUP / 1000, ls="--", color="k", label="end of warm-up")
    plt.xlabel("time (s)")
    plt.ylabel("arrivals per ms")
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    print(f"saved {path}")


if __name__ == "__main__":
    test_inverse()
    print("PASS  test_inverse")
    test_counts_per_block()
    print("PASS  test_counts_per_block")
    if "--plot" in sys.argv:
        plot()