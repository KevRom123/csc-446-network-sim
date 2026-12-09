"""
distributions.py  —  random service times + routing draws.
Owner: B (Kevin)

Every node gets its own random stream, so changing one node (Part 3, CRN)
doesn't shift the random numbers used by the others. All times in ms.
"""
import math
import numpy as np
from src import config


def lognormal_params(mean: float, sd: float) -> tuple[float, float]:
    """
    The spec gives the REAL mean and sd (ms). numpy's lognormal wants the
    mean/sd of log(X) instead, so convert:
        sigma^2 = ln(1 + sd^2 / mean^2)
        mu      = ln(mean) - sigma^2 / 2
    """
    sigma2 = math.log(1 + sd**2 / mean**2)
    return math.log(mean) - sigma2 / 2, math.sqrt(sigma2)


class Streams:
    """One numpy Generator per node + arrivals + each routing decision."""

    def __init__(self, seed: int):
        kids = np.random.SeedSequence(seed).spawn(10)
        self.svc = {n: np.random.default_rng(kids[n - 1]) for n in range(1, 8)}
        self.arrival = np.random.default_rng(kids[7])
        self.r_dpi = np.random.default_rng(kids[8])
        self.r_lb = np.random.default_rng(kids[9])

        # Pre-compute the lognormal conversion once.
        p1 = config.SERVICE[1]
        self._ln_mu, self._ln_sigma = lognormal_params(p1["mean"], p1["sd"])

    # ---------- routing ----------
    def route_dpi(self) -> int:
        """Node 2: 10% -> Node 6 (quarantine), else Node 3."""
        return 6 if self.r_dpi.random() < config.P_DPI_TO_QUARANTINE else 3

    def route_lb(self) -> int:
        """Node 3: 60% -> Node 4 (Cluster A), else Node 5 (Cluster B)."""
        return 4 if self.r_lb.random() < config.P_LB_TO_CLUSTER_A else 5

    # ---------- service times ----------
    def service_time(self, node: int) -> float:
        p = config.SERVICE[node]
        g = self.svc[node]
        d = p["dist"]

        if d == "lognormal":      # Node 1
            return g.lognormal(self._ln_mu, self._ln_sigma)
        if d == "exponential":    # Node 2 — numpy wants the MEAN = 1/rate
            return g.exponential(1.0 / p["rate"])
        if d == "triangular":     # Node 3
            return g.triangular(p["min"], p["mode"], p["max"])
        if d == "weibull":        # Node 4 — numpy's weibull has scale 1, so stretch it
            return p["scale"] * g.weibull(p["shape"])
        if d == "erlang":         # Node 5 — Erlang-k = gamma with whole-number shape k
            return g.gamma(p["k"], p["mean"] / p["k"])
        if d == "gamma":          # Node 6
            return g.gamma(p["shape"], p["scale"])
        if d == "uniform":        # Node 7
            return g.uniform(p["a"], p["b"])

        raise ValueError(f"unknown dist {d}")


def theory_mean_sd(node: int) -> tuple[float, float]:
    """True mean and sd of each node's service time (used by the tests)."""
    p = config.SERVICE[node]
    d = p["dist"]
    if d == "lognormal":
        return p["mean"], p["sd"]
    if d == "exponential":
        m = 1 / p["rate"]
        return m, m
    if d == "triangular":
        a, c, b = p["min"], p["mode"], p["max"]
        var = (a*a + b*b + c*c - a*b - a*c - b*c) / 18
        return (a + b + c) / 3, math.sqrt(var)
    if d == "weibull":
        k, lam = p["shape"], p["scale"]
        g1, g2 = math.gamma(1 + 1/k), math.gamma(1 + 2/k)
        return lam * g1, lam * math.sqrt(g2 - g1**2)
    if d == "erlang":
        m = p["mean"]
        return m, m / math.sqrt(p["k"])
    if d == "gamma":
        a, s = p["shape"], p["scale"]
        return a * s, math.sqrt(a) * s
    if d == "uniform":
        a, b = p["a"], p["b"]
        return (a + b) / 2, (b - a) / math.sqrt(12)
    raise ValueError(d)
