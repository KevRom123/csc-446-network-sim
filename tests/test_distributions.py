"""
test_distributions.py  —  checks every generator against theory.
Owner: B (Kevin)
Run from repo root:
    python -m tests.test_distributions          # checks + prints table
    python -m tests.test_distributions --plot   # also saves output/service_hist.png
"""
import sys
import numpy as np

from src import config
from src.distributions import Streams, theory_mean_sd

N = 200_000


def test_service_means_and_sds():
    s = Streams(1)
    for node in range(1, 8):
        x = np.array([s.service_time(node) for _ in range(N)])
        m, sd = theory_mean_sd(node)
        assert abs(x.mean() - m) / m < 0.01, (node, x.mean(), m)
        assert abs(x.std() - sd) / sd < 0.02, (node, x.std(), sd)
        assert (x > 0).all(), node


def test_routing_split():
    s = Streams(2)
    dpi = np.array([s.route_dpi() for _ in range(N)])
    lb = np.array([s.route_lb() for _ in range(N)])
    assert abs((dpi == 6).mean() - config.P_DPI_TO_QUARANTINE) < 0.005
    assert abs((lb == 4).mean() - config.P_LB_TO_CLUSTER_A) < 0.005


def print_table():
    s = Streams(1)
    print(f"{'node':>4} {'dist':>12} {'mean':>8} {'theory':>8} {'sd':>8} {'theory':>8}")
    for node in range(1, 8):
        x = np.array([s.service_time(node) for _ in range(N)])
        m, sd = theory_mean_sd(node)
        d = config.SERVICE[node]["dist"]
        print(f"{node:>4} {d:>12} {x.mean():8.3f} {m:8.3f} {x.std():8.3f} {sd:8.3f}")


def plot_histograms(path="output/service_hist.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    s = Streams(1)
    fig, axes = plt.subplots(2, 4, figsize=(14, 6))
    for node, ax in zip(range(1, 8), axes.flat):
        x = np.array([s.service_time(node) for _ in range(N)])
        ax.hist(x, bins=80, density=True)
        ax.set_title(f"Node {node}: {config.SERVICE[node]['dist']}")
        ax.set_xlabel("ms")
    axes.flat[-1].axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    print(f"saved {path}")


if __name__ == "__main__":
    test_service_means_and_sds()
    print("PASS  test_service_means_and_sds")
    test_routing_split()
    print("PASS  test_routing_split\n")
    print_table()
    if "--plot" in sys.argv:
        plot_histograms()