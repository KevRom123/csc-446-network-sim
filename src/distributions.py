"""
distributions.py  —  random service times + routing draws.
Owner: B

Right now every service time is a PLACEHOLDER exponential with the correct
mean, so A's engine can run on Day 1. Replace each TODO with the real thing.
Test each one alone: draw 100k samples, compare mean/var + histogram to theory.
"""
import numpy as np
from src import config


class Streams:
    """One numpy Generator per node + per routing decision (needed for CRN)."""

    def __init__(self, seed: int):
        ss = np.random.SeedSequence(seed)
        kids = ss.spawn(10)
        self.svc = {n: np.random.default_rng(kids[n - 1]) for n in range(1, 8)}
        self.arrival = np.random.default_rng(kids[7])
        self.r_dpi = np.random.default_rng(kids[8])
        self.r_lb = np.random.default_rng(kids[9])

    # ---------- routing ----------
    def route_dpi(self) -> int:
        return 6 if self.r_dpi.random() < config.P_DPI_TO_QUARANTINE else 3

    def route_lb(self) -> int:
        return 4 if self.r_lb.random() < config.P_LB_TO_CLUSTER_A else 5

    # ---------- service times ----------
    def service_time(self, node: int) -> float:
        p = config.SERVICE[node]
        g = self.svc[node]
        d = p["dist"]

        if d == "lognormal":
            # TODO(B): convert mean/sd -> log-scale mu, sigma, then g.lognormal(mu, sigma)
            return g.exponential(p["mean"])  # PLACEHOLDER
        if d == "exponential":
            # TODO(B): check -- numpy takes the MEAN (1/rate), not the rate
            return g.exponential(1.0 / p["rate"])
        if d == "triangular":
            # TODO(B): g.triangular(...)
            return g.exponential((p["min"] + p["mode"] + p["max"]) / 3)  # PLACEHOLDER
        if d == "weibull":
            # TODO(B): numpy weibull has scale 1 -> multiply by scale
            return g.exponential(5.42)  # PLACEHOLDER (true mean ~5.42)
        if d == "erlang":
            # TODO(B): sum of k exponentials, or g.gamma(k, mean/k)
            return g.exponential(p["mean"])  # PLACEHOLDER
        if d == "gamma":
            # TODO(B): g.gamma(shape, scale)
            return g.exponential(p["shape"] * p["scale"])  # PLACEHOLDER
        if d == "uniform":
            # TODO(B): g.uniform(a, b)
            return g.exponential((p["a"] + p["b"]) / 2)  # PLACEHOLDER

        raise ValueError(f"unknown dist {d}")
