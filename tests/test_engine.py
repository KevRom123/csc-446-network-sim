"""
test_engine.py  —  sanity checks for engine.py / nodes.py.
Owner: A (Ethan)

Run from repo root (no pytest needed):
    python -m tests.test_engine
(pytest also picks these up if installed: `pytest tests/`)
"""
from __future__ import annotations

import math
import numpy as np

from src import config, nodes as nodes_mod
from src.engine import EventList, run_replication
from src.interfaces import Packet, NODE_STATS_CSV_COLUMNS
from src.nodes import Node, Sink

COL = {name: i for i, name in enumerate(NODE_STATS_CSV_COLUMNS)}


def _erlang_c_L(lam, mu, c):
    """Analytic L for M/M/c."""
    a, rho = lam / mu, lam / (mu * c)
    p0 = 1.0 / (sum(a**n / math.factorial(n) for n in range(c))
                + a**c / (math.factorial(c) * (1 - rho)))
    Lq = p0 * a**c * rho / (math.factorial(c) * (1 - rho) ** 2)
    return Lq + a, Lq


def test_single_node_matches_mmc():
    """One Node fed by Poisson arrivals with exp service must match M/M/c theory."""
    lam, mu, c, T = 1.5, 1.0, 2, 400_000.0

    class FakeStreams:
        g = np.random.default_rng(1)

        def service_time(self, node):
            return self.g.exponential(1 / mu)

    sim = EventList()
    node = Node(7, c, sim, FakeStreams())          # node 7 routes to the Sink
    node.network = {8: Sink(sim)}
    g = np.random.default_rng(2)
    pid = iter(range(10**9))

    def arrival():
        node.arrive(Packet(next(pid), sim.now))
        sim.schedule(sim.now + g.exponential(1 / lam), arrival)

    sim.schedule(g.exponential(1 / lam), arrival)
    sim.run(1_000.0)
    node.reset_stats()
    sim.run(1_000.0 + T)
    row = node.stats_row(0)

    L_th, Lq_th = _erlang_c_L(lam, mu, c)
    assert abs(row[COL["L"]] - L_th) / L_th < 0.05, (row[COL["L"]], L_th)
    assert abs(row[COL["Lq"]] - Lq_th) / Lq_th < 0.07, (row[COL["Lq"]], Lq_th)
    assert abs(row[COL["utilization"]] - lam / (mu * c)) < 0.01


def test_littles_law_every_node():
    """L = lambda * W at all 7 nodes (baseline config)."""
    _, ns = run_replication(0, config.BASE_SEED)
    for r in ns:
        L, lamW = r[COL["L"]], r[COL["lambda"]] * r[COL["W"]]
        assert abs(L - lamW) / L < 0.03, (r[COL["node"]], L, lamW)


def test_flow_conservation():
    """Routing splits roughly match config, and every packet path is legal."""
    pk, ns = run_replication(0, config.BASE_SEED)
    arr = {r[COL["node"]]: r[COL["arrivals"]] for r in ns}
    assert abs(arr[6] / arr[2] - config.P_DPI_TO_QUARANTINE) < 0.01
    assert abs(arr[4] / arr[3] - config.P_LB_TO_CLUSTER_A) < 0.02
    legal = {"1-2-3-4-7", "1-2-3-5-7", "1-2-6-7"}
    assert {r[5] for r in pk} <= legal


def test_same_seed_is_reproducible():
    a = run_replication(0, 123, run_length=5_000.0)
    b = run_replication(0, 123, run_length=5_000.0)
    assert a == b


def test_blocking_node3():
    """Force Node 3 to fill up: 1 server, K = 3. Check the blocking mechanics."""
    K = 3
    max_seen = {"n": 0}
    orig_arrive = Node.arrive

    def checked_arrive(self, pkt):
        orig_arrive(self, pkt)
        if self.capacity is not None:
            max_seen["n"] = max(max_seen["n"], self.number_in_node())
            assert self.number_in_node() <= self.capacity

    nodes_mod.Node.arrive = checked_arrive
    try:
        _, blocked = run_replication(0, config.BASE_SEED, sizes_override={3: 1},
                                     node3_capacity=K, run_length=config.PEAK_START)
    finally:
        nodes_mod.Node.arrive = orig_arrive
    _, free = run_replication(0, config.BASE_SEED, run_length=config.PEAK_START)
    b = {r[COL["node"]]: r for r in blocked}
    f = {r[COL["node"]]: r for r in free}

    assert max_seen["n"] == K                       # buffer actually filled, never exceeded
    assert b[3][COL["block_prob"]] > 0.05
    assert b[2][COL["blocked_frac"]] > 0.01         # Node 2 servers spent time blocked
    assert b[6][COL["blocked_frac"]] == 0.0         # Node 6 never routes to Node 3
    assert b[2][COL["W"]] > f[2][COL["W"]]          # blocking inflates Node 2 delay
    # Little's Law must still hold at Node 2 when blocked time is counted
    L, lamW = b[2][COL["L"]], b[2][COL["lambda"]] * b[2][COL["W"]]
    assert abs(L - lamW) / L < 0.05, (L, lamW)


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS  {t.__name__}")
    print(f"\nall {len(tests)} tests passed")
