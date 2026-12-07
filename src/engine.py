"""
engine.py  —  event list + main simulation loop.
Owner: A (Ethan)

Quick check (from repo root):
    python -m src.engine            # one replication, prints per-node stats
"""
from __future__ import annotations

import heapq
import itertools

from src import config
from src.arrivals import NHPPArrivals
from src.distributions import Streams
from src.interfaces import Packet
from src.nodes import build_network


class EventList:
    """Min-heap of (time, tie_breaker, callback, args)."""

    def __init__(self):
        self.heap = []
        self.counter = itertools.count()   # breaks ties so equal times stay FIFO
        self.now = 0.0

    def schedule(self, t: float, fn, *args):
        heapq.heappush(self.heap, (t, next(self.counter), fn, args))

    def run(self, until: float):
        while self.heap and self.heap[0][0] <= until:
            t, _, fn, args = heapq.heappop(self.heap)
            self.now = t
            fn(*args)
        self.now = until


def run_replication(rep: int, seed: int, sizes_override: dict | None = None,
                    warmup: float | None = None, run_length: float | None = None,
                    node3_capacity: int | None = None):
    """
    Run ONE replication. Returns (packets_rows, node_stats_rows) matching
    interfaces.PACKETS_CSV_COLUMNS and NODE_STATS_CSV_COLUMNS (lists, in column order).

    sizes_override: e.g. {4: 7} for the capacity-planning experiments (Part 3).
    warmup, run_length: default to config.WARMUP / config.RUN_LENGTH.
        For Welch pilot runs use warmup=0 and read latency vs t_exit from packets_rows.
    node3_capacity: default config.NODE3_CAPACITY_K (override is for testing/sensitivity).

    What gets recorded (only the measurement window [warmup, warmup + run_length]):
      - packets_rows: every packet that reached the Sink during the window
        (so len(packets_rows) / run_length = throughput). A packet that entered
        before warm-up but exits after it is included with its full latency.
        Packets still inside the network at the end are not included.
      - node_stats_rows: one row per node 1..7, time averages over the window.
    """
    warmup = config.WARMUP if warmup is None else warmup
    run_length = config.RUN_LENGTH if run_length is None else run_length

    sim = EventList()
    streams = Streams(seed)
    arrivals = NHPPArrivals(streams)
    nodes, sink = build_network(sim, streams, sizes_override, node3_capacity)
    pids = itertools.count()

    def external_arrival():
        nodes[1].arrive(Packet(pid=next(pids), t_arrive=sim.now))
        sim.schedule(arrivals.next_arrival(sim.now), external_arrival)

    sim.schedule(arrivals.next_arrival(0.0), external_arrival)

    # Warm-up: run, then throw away all statistics (state is kept).
    sim.run(warmup)
    for node in nodes.values():
        node.reset_stats()
    sink.reset_stats()

    # Measurement window.
    sim.run(warmup + run_length)

    packets_rows = [
        [rep, p.pid, p.t_arrive, p.t_exit, p.t_exit - p.t_arrive, "-".join(map(str, p.path))]
        for p in sink.completed
    ]
    node_stats_rows = [nodes[n].stats_row(rep) for n in range(1, 8)]
    return packets_rows, node_stats_rows


if __name__ == "__main__":
    import time
    import pandas as pd
    from src.interfaces import NODE_STATS_CSV_COLUMNS

    t0 = time.perf_counter()
    pk, ns = run_replication(rep=0, seed=config.BASE_SEED)
    dt = time.perf_counter() - t0

    df = pd.DataFrame(ns, columns=NODE_STATS_CSV_COLUMNS).set_index("node")
    df["lambda*W"] = df["lambda"] * df["W"]
    pd.set_option("display.width", 200)
    print(df.drop(columns="rep").round(4))
    lat = [r[4] for r in pk]
    print(f"\ncompleted {len(pk)} packets in {config.RUN_LENGTH:.0f} ms "
          f"-> throughput {len(pk) / config.RUN_LENGTH:.4f} pkt/ms")
    print(f"mean latency {sum(lat) / len(lat):.3f} ms   (wall time {dt:.2f} s)")
